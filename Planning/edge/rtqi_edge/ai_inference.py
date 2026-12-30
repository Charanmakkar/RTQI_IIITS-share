"""AI Inference Engine supporting mock, ONNX Runtime, Ultralytics, and TensorRT backends."""

import logging
import time
from typing import Any, Callable, Dict, List, Optional

import numpy as np

from rtqi_edge.camera_manager import CameraFrame
from rtqi_edge.frame_processor import ProcessedFrame

logger = logging.getLogger("rtqi_edge.ai_inference")


class DetectionCandidate(object):
    """Single model detection mapped to normalized [0..1] raw frame coordinates."""

    def __init__(
        self,
        class_name,
        confidence,
        bbox_x1,
        bbox_y1,
        bbox_x2,
        bbox_y2,
        frame_width,
        frame_height,
    ):
        # type: (str, float, float, float, float, float, int, int) -> None
        self.class_name = str(class_name)
        self.confidence = float(confidence)
        self.bbox_x1 = max(0.0, min(1.0, float(bbox_x1)))
        self.bbox_y1 = max(0.0, min(1.0, float(bbox_y1)))
        self.bbox_x2 = max(0.0, min(1.0, float(bbox_x2)))
        self.bbox_y2 = max(0.0, min(1.0, float(bbox_y2)))
        self.frame_width = int(frame_width)
        self.frame_height = int(frame_height)


class InferenceResult(object):
    """Container for per-frame inference outputs and timing."""

    def __init__(self, candidates, latency_ms, model_version, backend):
        # type: (List[DetectionCandidate], float, str, str) -> None
        self.candidates = candidates
        self.latency_ms = float(latency_ms)
        self.model_version = model_version
        self.backend = backend


class AIInferenceEngine(object):
    """Multi-backend pothole inference engine with deterministic test/mock support."""

    def __init__(
        self,
        backend="mock",
        model_path=None,
        model_version="yolov8n-pothole-v1.0.0",
        confidence_threshold=0.35,
        class_names=None,
        mock_predictor=None,
        trt_module=None,
        cuda_module=None,
    ):
        # type: (str, Optional[str], str, float, Optional[List[str]], Optional[Callable[[CameraFrame, ProcessedFrame], List[DetectionCandidate]]], Any, Any) -> None
        self.backend = backend
        self.model_path = model_path
        self.model_version = model_version
        self.confidence_threshold = float(confidence_threshold)
        self.class_names = list(class_names) if class_names else ["pothole"]
        self._mock_predictor = mock_predictor

        self._ort_session = None  # type: Any
        self._ort_input_name = None  # type: Optional[str]
        self._ultra_model = None  # type: Any
        self._trt_module = trt_module  # type: Any
        self._trt_cuda = cuda_module  # type: Any
        self._trt_engine = None  # type: Any
        self._trt_context = None  # type: Any
        self._trt_inputs = []  # type: List[Dict[str, Any]]
        self._trt_outputs = []  # type: List[Dict[str, Any]]
        self._trt_bindings = []  # type: List[int]
        self._trt_stream = None  # type: Any
        self._trt_cached_input_shape = None  # type: Optional[tuple]
        self._initialized = False
        self._latency_ema_ms = 0.0
        self._fps_ema = 0.0

    def initialize(self):
        # type: () -> None
        if self._initialized:
            return
        if self.backend == "mock":
            self._initialized = True
            return

        if self.backend == "onnx":
            if not self.model_path:
                raise ValueError("model_path is required for onnx backend")
            import onnxruntime as ort  # type: ignore

            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            available = ort.get_available_providers()
            selected = [p for p in providers if p in available] or ["CPUExecutionProvider"]
            self._ort_session = ort.InferenceSession(self.model_path, providers=selected)
            self._ort_input_name = self._ort_session.get_inputs()[0].name
            self._initialized = True
            return

        if self.backend == "ultralytics":
            if not self.model_path:
                raise ValueError("model_path is required for ultralytics backend")
            from ultralytics import YOLO  # type: ignore

            self._ultra_model = YOLO(self.model_path)
            self._initialized = True
            return

        if self.backend == "tensorrt":
            if not self.model_path:
                raise ValueError("model_path is required for tensorrt backend")
            trt = self._trt_module
            if trt is None:
                import tensorrt as trt  # type: ignore
                self._trt_module = trt

            cuda = self._trt_cuda
            if cuda is None:
                try:
                    import pycuda.driver as cuda  # type: ignore
                    import pycuda.autoinit  # noqa: F401  # type: ignore
                except ImportError as exc:
                    raise RuntimeError("TensorRT execution requires pycuda on Jetson hardware") from exc
                self._trt_cuda = cuda

            trt_logger = trt.Logger(trt.Logger.WARNING)
            with open(self.model_path, "rb") as f:
                engine_bytes = f.read()
            runtime = trt.Runtime(trt_logger)
            engine = runtime.deserialize_cuda_engine(engine_bytes)
            if engine is None:
                raise RuntimeError("Failed to deserialize TensorRT engine: {}".format(self.model_path))
            self._trt_engine = engine
            self._trt_context = engine.create_execution_context()
            self._trt_stream = cuda.Stream() if hasattr(cuda, "Stream") else None
            self._trt_inputs = []
            self._trt_outputs = []
            self._trt_bindings = []
            self._trt_cached_input_shape = None
            # Pre-allocate static bindings if engine input shape is concrete (no -1 dynamic dims)
            static_shape = self._get_static_trt_input_shape()
            if static_shape is not None:
                self._allocate_trt_buffers(static_shape)
            self._initialized = True
            return

        raise ValueError("Unsupported inference backend: {}".format(self.backend))

    def _get_static_trt_input_shape(self):
        # type: () -> Optional[tuple]
        engine = self._trt_engine
        if engine is None or not hasattr(engine, "num_bindings"):
            return None
        for idx in range(int(engine.num_bindings)):
            if engine.binding_is_input(idx):
                shape = tuple(int(dim) for dim in engine.get_binding_shape(idx))
                if all(dim > 0 for dim in shape):
                    return shape
                return None
        return None

    def _free_trt_buffers(self):
        # type: () -> None
        for buf in list(self._trt_inputs) + list(self._trt_outputs):
            dev = buf.get("device")
            if dev is not None and hasattr(dev, "free"):
                try:
                    dev.free()
                except Exception:
                    pass
        self._trt_inputs = []
        self._trt_outputs = []
        self._trt_bindings = []
        self._trt_cached_input_shape = None

    def _allocate_trt_buffers(self, input_shape):
        # type: (tuple) -> None
        engine = self._trt_engine
        context = self._trt_context
        trt = self._trt_module
        cuda = self._trt_cuda

        self._free_trt_buffers()

        inputs = []  # type: List[Dict[str, Any]]
        outputs = []  # type: List[Dict[str, Any]]
        bindings = []  # type: List[int]

        num_bindings = int(engine.num_bindings)
        for idx in range(num_bindings):
            is_input = bool(engine.binding_is_input(idx))
            raw_shape = tuple(int(d) for d in engine.get_binding_shape(idx))
            if is_input and hasattr(context, "set_binding_shape"):
                if any(d <= 0 for d in raw_shape) or raw_shape != tuple(input_shape):
                    context.set_binding_shape(idx, tuple(int(d) for d in input_shape))

            if hasattr(context, "get_binding_shape"):
                binding_shape = tuple(int(d) for d in context.get_binding_shape(idx))
            else:
                binding_shape = raw_shape

            if is_input and any(d <= 0 for d in binding_shape):
                binding_shape = tuple(int(d) for d in input_shape)
            if any(d <= 0 for d in binding_shape):
                raise RuntimeError("Unresolved dynamic TensorRT binding shape at index {}: {}".format(idx, binding_shape))

            if hasattr(trt, "nptype") and hasattr(engine, "get_binding_dtype"):
                dtype = np.dtype(trt.nptype(engine.get_binding_dtype(idx)))
            else:
                dtype = np.dtype(np.float32)

            volume = 1
            for dim in binding_shape:
                volume *= int(dim)

            if hasattr(cuda, "pagelocked_empty"):
                host_mem = cuda.pagelocked_empty(volume, dtype)
            else:
                host_mem = np.empty(volume, dtype=dtype)
            device_mem = cuda.mem_alloc(host_mem.nbytes)
            bindings.append(int(device_mem))

            entry = {
                "index": idx,
                "shape": binding_shape,
                "dtype": dtype,
                "host": host_mem,
                "device": device_mem,
            }
            if is_input:
                inputs.append(entry)
            else:
                outputs.append(entry)

        if not inputs or not outputs:
            raise RuntimeError("TensorRT engine must define at least one input and one output binding")

        self._trt_inputs = inputs
        self._trt_outputs = outputs
        self._trt_bindings = bindings
        self._trt_cached_input_shape = tuple(int(d) for d in input_shape)

    def _run_tensorrt(self, processed):
        # type: (ProcessedFrame) -> List[DetectionCandidate]
        input_arr = np.ascontiguousarray(processed.tensor_nchw, dtype=np.float32)
        input_shape = tuple(int(d) for d in input_arr.shape)
        if not self._trt_inputs or self._trt_cached_input_shape != input_shape:
            self._allocate_trt_buffers(input_shape)

        cuda = self._trt_cuda
        context = self._trt_context
        stream = self._trt_stream
        primary_input = self._trt_inputs[0]
        np.copyto(primary_input["host"], input_arr.astype(primary_input["dtype"], copy=False).ravel())

        use_async = (
            stream is not None
            and hasattr(cuda, "memcpy_htod_async")
            and hasattr(cuda, "memcpy_dtoh_async")
            and hasattr(context, "execute_async_v2")
        )
        if use_async:
            for inp in self._trt_inputs:
                cuda.memcpy_htod_async(inp["device"], inp["host"], stream)
            ok = context.execute_async_v2(bindings=self._trt_bindings, stream_handle=stream.handle)
            if ok is False:
                raise RuntimeError("TensorRT execute_async_v2 failed")
            for out in self._trt_outputs:
                cuda.memcpy_dtoh_async(out["host"], out["device"], stream)
            stream.synchronize()
        else:
            for inp in self._trt_inputs:
                cuda.memcpy_htod(inp["device"], inp["host"])
            ok = context.execute_v2(self._trt_bindings)
            if ok is False:
                raise RuntimeError("TensorRT execute_v2 failed")
            for out in self._trt_outputs:
                cuda.memcpy_dtoh(out["host"], out["device"])

        raw_out = np.asarray(self._trt_outputs[0]["host"]).reshape(self._trt_outputs[0]["shape"])
        return self._decode_yolo_output(raw_out, processed)

    @staticmethod
    def _letterbox_xyxy_to_raw_norm(x1, y1, x2, y2, processed):
        # type: (float, float, float, float, ProcessedFrame) -> List[float]
        pad_x, pad_y = processed.pad_xy
        sx, sy = processed.scale_ratio
        roi_ox, roi_oy = processed.roi_offset

        rx1 = (x1 - pad_x) / sx + roi_ox
        ry1 = (y1 - pad_y) / sy + roi_oy
        rx2 = (x2 - pad_x) / sx + roi_ox
        ry2 = (y2 - pad_y) / sy + roi_oy

        w = float(max(1, processed.original_width))
        h = float(max(1, processed.original_height))
        return [
            max(0.0, min(1.0, rx1 / w)),
            max(0.0, min(1.0, ry1 / h)),
            max(0.0, min(1.0, rx2 / w)),
            max(0.0, min(1.0, ry2 / h)),
        ]

    def _decode_yolo_output(self, raw_output, processed):
        # type: (np.ndarray, ProcessedFrame) -> List[DetectionCandidate]
        arr = np.squeeze(raw_output)
        if arr.ndim != 2 or arr.size == 0:
            return []
        num_classes = len(self.class_names)
        expected_cols = 4 + num_classes
        expected_cols_with_obj = 5 + num_classes

        # Support YOLOv8 (4+nc, N) or (N, 4+nc) or (N, 6) [x1, y1, x2, y2, conf, cls]
        if num_classes != 2 and arr.shape[1] == 6 and arr.shape[0] != 6:
            rows = arr
            candidates = []
            for row in rows:
                conf = float(row[4])
                if conf < self.confidence_threshold:
                    continue
                cls_id = int(row[5])
                cls_name = self.class_names[cls_id] if 0 <= cls_id < len(self.class_names) else "pothole"
                coords = self._letterbox_xyxy_to_raw_norm(row[0], row[1], row[2], row[3], processed)
                candidates.append(
                    DetectionCandidate(
                        class_name=cls_name,
                        confidence=conf,
                        bbox_x1=coords[0],
                        bbox_y1=coords[1],
                        bbox_x2=coords[2],
                        bbox_y2=coords[3],
                        frame_width=processed.original_width,
                        frame_height=processed.original_height,
                    )
                )
            return candidates

        if arr.shape[1] == expected_cols and arr.shape[0] != expected_cols:
            pass
        elif arr.shape[0] == expected_cols and arr.shape[1] != expected_cols:
            arr = arr.T  # (4 + num_classes, N) -> (N, 4 + num_classes)
        elif arr.shape[1] == expected_cols_with_obj and arr.shape[0] != expected_cols_with_obj:
            pass
        elif arr.shape[0] == expected_cols_with_obj and arr.shape[1] != expected_cols_with_obj:
            arr = arr.T  # (4 + 1 + num_classes, N) -> (N, 4 + 1 + num_classes)
        elif arr.shape[0] < arr.shape[1]:
            arr = arr.T  # Fallback heuristic for unknown column count
        num_cols = arr.shape[1]
        if num_cols < 5:
            return []

        candidates = []
        for row in arr:
            cx, cy, bw, bh = float(row[0]), float(row[1]), float(row[2]), float(row[3])
            scores = row[4:]
            cls_id = int(np.argmax(scores))
            conf = float(scores[cls_id])
            if conf < self.confidence_threshold:
                continue
            cls_name = self.class_names[cls_id] if 0 <= cls_id < len(self.class_names) else "pothole"
            coords = self._letterbox_xyxy_to_raw_norm(
                cx - bw / 2.0,
                cy - bh / 2.0,
                cx + bw / 2.0,
                cy + bh / 2.0,
                processed,
            )
            candidates.append(
                DetectionCandidate(
                    class_name=cls_name,
                    confidence=conf,
                    bbox_x1=coords[0],
                    bbox_y1=coords[1],
                    bbox_x2=coords[2],
                    bbox_y2=coords[3],
                    frame_width=processed.original_width,
                    frame_height=processed.original_height,
                )
            )
        return candidates

    def _run_mock(self, frame, processed):
        # type: (CameraFrame, ProcessedFrame) -> List[DetectionCandidate]
        if self._mock_predictor is not None:
            return self._mock_predictor(frame, processed)

        # Honor synthetic camera frame annotations if present
        syn = frame.metadata.get("synthetic_potholes") if isinstance(frame.metadata, dict) else None
        if isinstance(syn, list) and syn:
            out = []
            for item in syn:
                conf = float(item.get("confidence", 0.9))
                if conf < self.confidence_threshold:
                    continue
                b = item.get("bbox_norm", [0.35, 0.55, 0.55, 0.75])
                out.append(
                    DetectionCandidate(
                        class_name=str(item.get("class_name", "pothole")),
                        confidence=conf,
                        bbox_x1=b[0],
                        bbox_y1=b[1],
                        bbox_x2=b[2],
                        bbox_y2=b[3],
                        frame_width=frame.width,
                        frame_height=frame.height,
                    )
                )
            return out
        return []

    def infer(self, frame, processed):
        # type: (CameraFrame, ProcessedFrame) -> InferenceResult
        if not self._initialized:
            self.initialize()

        t0 = time.monotonic()
        candidates = []  # type: List[DetectionCandidate]

        if self.backend == "mock":
            candidates = self._run_mock(frame, processed)
        elif self.backend == "onnx":
            outputs = self._ort_session.run(None, {self._ort_input_name: processed.tensor_nchw})
            if outputs:
                candidates = self._decode_yolo_output(outputs[0], processed)
        elif self.backend == "ultralytics":
            results = self._ultra_model.predict(
                source=frame.image_bgr,
                conf=self.confidence_threshold,
                verbose=False,
            )
            for res in results:
                boxes = getattr(res, "boxes", None)
                if boxes is None:
                    continue
                xyxyn = boxes.xyxyn.cpu().numpy()
                confs = boxes.conf.cpu().numpy()
                clss = boxes.cls.cpu().numpy()
                for idx in range(len(confs)):
                    cls_id = int(clss[idx])
                    cls_name = self.class_names[cls_id] if 0 <= cls_id < len(self.class_names) else "pothole"
                    b = xyxyn[idx]
                    candidates.append(
                        DetectionCandidate(
                            class_name=cls_name,
                            confidence=float(confs[idx]),
                            bbox_x1=float(b[0]),
                            bbox_y1=float(b[1]),
                            bbox_x2=float(b[2]),
                            bbox_y2=float(b[3]),
                            frame_width=frame.width,
                            frame_height=frame.height,
                        )
                    )
        elif self.backend == "tensorrt":
            if self._trt_context is None or self._trt_engine is None or self._trt_cuda is None:
                raise RuntimeError("TensorRT execution requires pycuda on Jetson hardware")
            candidates = self._run_tensorrt(processed)

        elapsed_ms = max(0.01, (time.monotonic() - t0) * 1000.0)
        self._latency_ema_ms = elapsed_ms if self._latency_ema_ms <= 0.0 else (0.2 * elapsed_ms + 0.8 * self._latency_ema_ms)
        inst_fps = 1000.0 / elapsed_ms
        self._fps_ema = inst_fps if self._fps_ema <= 0.0 else (0.2 * inst_fps + 0.8 * self._fps_ema)

        return InferenceResult(
            candidates=candidates,
            latency_ms=round(elapsed_ms, 3),
            model_version=self.model_version,
            backend=self.backend,
        )

    def get_metrics(self):
        # type: () -> Dict[str, float]
        return {
            "inference_latency_ms": round(self._latency_ema_ms, 2),
            "inference_fps": round(self._fps_ema, 2),
        }
