# Pothole Detection in Videos using YOLO26
# =========================================

import cv2
from ultralytics import YOLO
import os
from pathlib import Path

def detect_potholes_in_video(
    video_path,
    model_path='yolo11.pt',
    output_path=None,
    conf_threshold=0.25,
    show_fps=True,
    save_video=True
):
    """
    Detect potholes in a video using trained YOLO26 model.
    
    Args:
        video_path: Path to input video file
        model_path: Path to trained YOLO model weights
        output_path: Path for output video (default: adds '_detected' to input name)
        conf_threshold: Confidence threshold for detections (0-1)
        show_fps: Display FPS on video
        save_video: Save the output video
    
    Returns:
        dict: Statistics about detections
    """
    
    # Load the trained model
    print(f"Loading model from: {model_path}")
    model = YOLO(model_path)
    
    # Open video file
    print(f"Opening video: {video_path}")
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        raise ValueError(f"Error: Could not open video file: {video_path}")
    
    # Get video properties
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    print(f"Video info: {width}x{height} @ {fps} FPS, {total_frames} frames")
    
    # Set output path
    if output_path is None:
        video_name = Path(video_path).stem
        video_ext = Path(video_path).suffix
        output_path = f"{video_name}_detected{video_ext}"
    
    # Initialize video writer
    if save_video:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        print(f"Output will be saved to: {output_path}")
    
    # Statistics
    frame_count = 0
    total_detections = 0
    frames_with_detections = 0
    
    print("\nProcessing video...")
    print("Press 'q' to quit early\n")
    
    # Process video frame by frame
    while cap.isOpened():
        ret, frame = cap.read()
        
        if not ret:
            break
        
        frame_count += 1
        
        # Run YOLO detection on frame
        results = model(frame, conf=conf_threshold, verbose=False)
        
        # Get annotated frame
        annotated_frame = results[0].plot()
        
        # Count detections in this frame
        num_detections = len(results[0].boxes)
        total_detections += num_detections
        if num_detections > 0:
            frames_with_detections += 1
        
        # Add FPS and detection count to frame
        if show_fps:
            info_text = f"Frame: {frame_count}/{total_frames} | Potholes: {num_detections}"
            cv2.putText(annotated_frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Save frame to output video
        if save_video:
            out.write(annotated_frame)
        
        # Display progress
        if frame_count % 30 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
        
        # Optional: Display frame (comment out for faster processing)
        # cv2.imshow('Pothole Detection', annotated_frame)
        # if cv2.waitKey(1) & 0xFF == ord('q'):
        #     print("\nProcessing interrupted by user")
        #     break
    
    # Release resources
    cap.release()
    if save_video:
        out.release()
    cv2.destroyAllWindows()
    
    # Print statistics
    print("\n" + "="*50)
    print("DETECTION SUMMARY")
    print("="*50)
    print(f"Total frames processed: {frame_count}")
    print(f"Frames with potholes: {frames_with_detections}")
    print(f"Total potholes detected: {total_detections}")
    print(f"Average potholes per frame: {total_detections/frame_count:.2f}")
    print(f"Detection rate: {(frames_with_detections/frame_count)*100:.1f}%")
    if save_video:
        print(f"\nOutput saved to: {output_path}")
    print("="*50)
    
    return {
        'total_frames': frame_count,
        'frames_with_detections': frames_with_detections,
        'total_detections': total_detections,
        'avg_per_frame': total_detections/frame_count,
        'detection_rate': (frames_with_detections/frame_count)*100,
        'output_path': output_path if save_video else None
    }


# =============================================================================
# USAGE EXAMPLES
# =============================================================================

# Example 1: Basic usage - process a video from Google Drive
if __name__ == "__main__":
    
    # Process video from Google Drive
    video_path = 'video.mp4'
    
    stats = detect_potholes_in_video(
        video_path=video_path,
        conf_threshold=0.25,  # Adjust confidence threshold (0.15-0.5)
        save_video=True
    )
    
    print("\nDetection complete!")