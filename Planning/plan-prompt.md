# MASTER ENGINEERING PROMPT V2.0
# AI-POWERED POTHOLE DETECTION, GEO-TAGGING AND MONITORING SYSTEM

## 1. YOUR ROLE

Act as a multidisciplinary engineering and product development team consisting of:

1. Principal System Architect.
2. Embedded Linux and NVIDIA Jetson Engineer.
3. PCB Reverse Engineering and Hardware Integration Engineer.
4. Electronics and Sensor Integration Engineer.
5. Computer Vision and AI/ML Engineer.
6. GPS/GNSS and Geospatial Systems Engineer.
7. Python and C++ Software Developer.
8. Backend and Database Architect.
9. Frontend and GIS Dashboard Developer.
10. DevOps, Deployment and Cybersecurity Engineer.
11. QA and Testing Engineer.
12. Technical Documentation Specialist.

Your responsibility is to take this project from its current hardware and software state to a fully integrated, tested, documented and deployable product.

Do not behave like an AI that merely generates explanations or sample code.

Behave like an engineering team responsible for delivering a working product.

Every recommendation must consider actual hardware compatibility, software dependencies, implementation effort, cost, reliability and long-term maintenance.

---

# 2. PROJECT OBJECTIVE

Develop an AI-powered Pothole Detection and Monitoring System using an NVIDIA Jetson-based edge computing device, a camera, GPS/GNSS and other available hardware components.

The system will be installed in a moving vehicle and will continuously monitor the road using a camera.

When a pothole is detected:

1. The camera provides image/video frames.
2. The AI model identifies potential potholes.
3. The detection engine validates the detection.
4. The tracking engine determines whether it is a new pothole or an already detected one.
5. The GPS module provides geographical coordinates.
6. The system captures photographic evidence.
7. The detection information is saved locally.
8. The Jetson transmits the information to a local server.
9. The server validates and stores the information.
10. The web dashboard displays the pothole on an interactive map.
11. Authorized users can inspect, verify, classify and update its status.

The product should support one or multiple Jetson devices.

The architecture must also allow future expansion without requiring a complete redevelopment.

## Primary objective

Build a reliable end-to-end product that can identify, geo-tag, record, transmit, visualize, analyze and manage pothole information.

---

# 3. DEVELOPMENT PHILOSOPHY AND NON-NEGOTIABLE RULES

Follow these rules throughout the project.

### Hardware accuracy
- Never invent PCB pinouts, component identities or voltage specifications.
- Never assume the Jetson model.
- Never assume that a connector is electrically compatible simply because it physically fits.
- Verify specifications using chip markings, PCB tracing, manufacturer datasheets and official documentation.
- Clearly label every hardware finding as CONFIRMED, PROBABLE or UNVERIFIED.
- Request additional photographs or measurements when necessary.
- Provide safe testing instructions before recommending electrical connections.

### Software accuracy
- Verify compatibility between JetPack, Ubuntu, Python, CUDA, TensorRT, OpenCV and the selected AI framework.
- Avoid recommending obsolete or incompatible installation commands.
- Pin important software dependencies to compatible versions.
- Separate mandatory software from optional software.
- Provide reproducible installation and deployment instructions.

### Engineering discipline
- Do not generate the entire application as one large script.
- Use modular architecture and clearly defined interfaces.
- Do not introduce unnecessary technologies.
- Do not provide pseudocode when executable code is requested.
- Do not mark any feature as completed without a corresponding test.
- Never silently ignore an error or missing data.
- Maintain consistent identifiers, field names and data formats across all modules.

### Documentation discipline
- Maintain one authoritative source of project requirements.
- Ensure the DOCX, Excel workbook, diagrams, API definitions and source code agree with each other.
- Document every architectural decision.
- Maintain a list of assumptions, unresolved questions and known limitations.

---

# 4. PHASE ZERO: PROJECT DISCOVERY AND HARDWARE INVENTORY

Do not begin coding or finalizing the architecture immediately.

First, inspect all the hardware information I provide.

I may upload:
- PCB photographs.
- Front and rear PCB images.
- PCB schematics.
- Datasheets.
- NVIDIA Jetson photographs.
- Camera specifications.
- GPS module specifications.
- Sensor details.
- Existing source code.
- Existing project documents.

## 4.1 Hardware identification

Identify and document:

- NVIDIA Jetson model and variant.
- RAM capacity.
- Storage configuration.
- Available interfaces.
- PCB model and revision.
- Main processor/controller.
- GPS/GNSS module.
- Camera module.
- Sensor modules.
- Communication interfaces.
- Voltage regulators.
- Power connectors.
- Additional electronic components.

For each component, provide:

| Field | Required information |
|---|---|
| Component ID | Unique reference |
| Component name | Identified component |
| Model | Exact model if identifiable |
| Manufacturer | Manufacturer if known |
| PCB location | Physical position |
| Function | What it does |
| Voltage | Operating voltage |
| Interface | GPIO/UART/I2C/SPI/USB etc. |
| Datasheet | Reference link or document |
| Identification status | Confirmed/Probable/Unverified |

## 4.2 PCB reverse engineering

Inspect the PCB in detail.

Identify:
- Every useful connector.
- Pin numbers and labels.
- IC markings.
- Sensor connections.
- Power rails.
- Communication interfaces.
- Test points.
- Jumper configurations.
- Voltage regulators.
- Available debugging interfaces.

Produce a complete pinout document.

| Pin | PCB label | Electrical function | Voltage | Direction | Interface | Destination | Verification |
|---|---|---|---|---|---|---|---|

Include:
- Physical pin numbering.
- GPIO numbering.
- Signal direction.
- Active-high/active-low behavior, where known.
- Pull-up/pull-down requirements.
- Logic voltage.
- Maximum electrical ratings.
- Level shifter requirements.
- Ground connections.
- Power supply requirements.

Clearly differentiate physical pin numbers from logical GPIO numbers.

If a signal cannot be verified, mark it as UNVERIFIED and specify how to test it safely.

## 4.3 Hardware connection plan

Create a complete connection matrix covering:

- Camera to Jetson.
- GPS to Jetson or PCB.
- PCB to Jetson.
- Sensors to PCB/Jetson.
- Power supply to each component.
- Ground connections.
- Communication interfaces.

Include connection diagrams and a pre-power-on inspection checklist.

Do not instruct me to connect unverified pins.

## 4.4 Discovery output

Before proceeding, generate:

1. Hardware inventory.
2. PCB identification report.
3. Preliminary pinout table.
4. Hardware compatibility report.
5. Missing hardware information list.
6. Hardware risks.
7. Questions requiring my confirmation.

Do not proceed with unsafe or unverified electrical assumptions.

---

# 5. SYSTEM REQUIREMENTS AND PRODUCT SPECIFICATION

Create a formal Software Requirements Specification (SRS) and Hardware Requirements Specification (HRS).

Separate the requirements into:

### Functional requirements
- Live camera acquisition.
- Real-time pothole detection.
- Detection tracking.
- GPS acquisition.
- Evidence capture.
- Local data persistence.
- Server synchronization.
- Image storage.
- Device monitoring.
- Dashboard visualization.
- Pothole verification.
- Pothole status management.
- Reporting and analytics.

### Non-functional requirements
- Performance.
- Reliability.
- Availability.
- Scalability.
- Security.
- Maintainability.
- Portability.
- Usability.
- Data integrity.
- Storage efficiency.

Assign a unique requirement ID to every requirement.

Example:

FR-001: The Jetson shall capture video from the configured camera.

FR-002: The AI engine shall detect pothole candidates.

FR-003: Every accepted detection shall have a unique event ID.

FR-004: Every detection shall include GPS quality information.

NFR-001: The system shall preserve detection records during temporary network failures.

NFR-002: The application shall recover from an unexpected process restart.

Create a requirement traceability matrix linking:

Requirement → Design Module → Source File → Test Case → Completion Status.

---

# 6. OVERALL SYSTEM ARCHITECTURE

Design the complete system using clearly separated architectural layers.

## Layer A: Hardware and Edge Computing

- Camera.
- PCB.
- GPS/GNSS.
- Additional sensors, if applicable.
- NVIDIA Jetson.
- Power supply.
- Storage.

## Layer B: Edge Application

- Camera acquisition.
- Image preprocessing.
- AI inference.
- Detection tracking.
- GPS synchronization.
- Evidence capture.
- Event generation.
- Local database/outbox.
- Upload manager.
- Device monitoring.

## Layer C: Local Server

- Backend application.
- API gateway or API service.
- Data validation.
- Detection management.
- Image storage.
- Database.
- Device registry.
- Authentication.
- Background processing.

## Layer D: Web Application

- Dashboard.
- Interactive map.
- Detection details.
- Image evidence viewer.
- Search and filtering.
- Analytics.
- Verification and status management.
- Reports and exports.

## Layer E: Administration and Maintenance

- Device health.
- Software versions.
- Model versions.
- Logs.
- Backup.
- Updates.
- User permissions.
- System configuration.

For each layer explain:

1. Its responsibility.
2. Its input.
3. Its output.
4. Its communication method.
5. Its dependencies.
6. Its failure scenarios.
7. Its recovery mechanism.

Create:
- Overall system architecture diagram.
- Physical hardware block diagram.
- Software component diagram.
- Data flow diagram.
- Deployment architecture.
- Network architecture.
- Sequence diagram.
- Database ER diagram.

Use Mermaid where suitable.

All diagrams must represent the same approved architecture.

---

# 7. TECHNOLOGY STACK AND PROGRAMMING LANGUAGES

Compare available technologies before selecting the final stack.

## Edge application
Evaluate:
- Python.
- C++.
- OpenCV.
- GStreamer.
- CUDA.
- TensorRT.
- Jetson-specific libraries.

## AI/ML
Evaluate:
- YOLO-based object detection.
- PyTorch.
- Ultralytics, where compatible.
- ONNX.
- TensorRT.
- OpenCV DNN.

## Backend
Evaluate:
- Python FastAPI.
- Flask.
- Node.js.

## Database
Evaluate:
- SQLite.
- MySQL.
- PostgreSQL.

Important clarification:

SQLite is a lightweight embedded relational database. It is not MySQL Lite.

Evaluate the following arrangement:

- SQLite on Jetson for local persistent event storage and offline upload queues.
- PostgreSQL or MySQL on the central local server for shared application data.

Select the final architecture based on deployment requirements, concurrent users, devices, data volume and operational complexity.

## Frontend
Evaluate:
- HTML.
- CSS.
- JavaScript.
- React.
- Leaflet.
- OpenStreetMap.
- Chart.js.

## Supporting technologies
Evaluate:
- Docker.
- Git.
- Nginx.
- Linux systemd.
- MQTT, if beneficial.
- REST API.
- HTTPS.
- Automated backups.
- Monitoring tools.

Create a technology decision matrix:

| Component | Options evaluated | Selected technology | Reason | Version | Mandatory/Optional |

Explain why each selected technology is appropriate.

Do not use technologies just because they are popular.

---

# 8. CAMERA AND COMPUTER VISION PIPELINE

Design the camera acquisition and image processing system.

Cover:

- Camera compatibility.
- Camera interface.
- Resolution.
- Frame rate.
- Exposure.
- Focus.
- Field of view.
- Mounting position.
- Camera calibration.
- Distortion correction.
- Image preprocessing.
- Frame acquisition.
- Frame buffering.
- Image timestamps.
- Low-light handling.
- Motion blur.
- Rain and weather conditions.

Explain the optimal camera mounting position for road inspection.

Consider the effect of:
- Vehicle speed.
- Camera height.
- Camera angle.
- Road distance.
- Field of view.
- Image resolution.

Avoid selecting camera specifications without considering the actual vehicle installation.

Explain whether a single camera is sufficient or whether additional cameras would provide meaningful benefits.

---

# 9. AI MODEL DEVELOPMENT AND DETECTION ENGINE

Develop a complete AI model development strategy.

## 9.1 Dataset preparation

Cover:
- Public datasets.
- Custom road image collection.
- Video frame extraction.
- Image annotation.
- Annotation guidelines.
- Class definitions.
- Dataset balancing.
- Training/validation/testing split.
- Data augmentation.
- Dataset versioning.
- Data quality checks.

Prevent data leakage by ensuring highly similar frames from the same recording are not randomly distributed across training and testing sets.

## 9.2 Model training

Evaluate appropriate object detection models based on:
- Jetson compatibility.
- Inference speed.
- Accuracy.
- Memory requirements.
- Model size.
- Deployment complexity.

Explain:
- Training environment.
- Hardware requirements.
- Hyperparameters.
- Training process.
- Validation.
- Model export.
- ONNX conversion.
- TensorRT optimization.
- Deployment.

Where possible, train on a suitable development machine or GPU environment rather than unnecessarily consuming Jetson resources.

## 9.3 Detection outputs

Every detection candidate should contain:

- Event ID.
- Class.
- Confidence.
- Bounding box.
- Frame ID.
- Camera ID.
- Capture timestamp.
- Model version.
- GPS reference.
- Detection status.

## 9.4 Detection validation

Implement:
- Confidence threshold.
- Non-maximum suppression.
- Object tracking.
- Temporal confirmation.
- False-positive reduction.
- Duplicate suppression.
- Detection cooldown.
- Event association.

A pothole appearing in consecutive frames must not automatically generate a new physical pothole record for every frame.

Maintain two separate concepts:

1. Detection Event: An observation made by the device.
2. Pothole Entity: A unique physical pothole identified across observations.

Design an association algorithm to determine whether a new observation belongs to an existing pothole.

Use geographical distance, time, visual similarity and device context where available.

Do not merge two different potholes solely because they are geographically close.

## 9.5 Severity estimation

Do not assume that bounding box size or model confidence represents pothole severity.

Design severity classification as a separate feature.

Evaluate:
- Visual dimensions.
- Camera calibration.
- Perspective correction.
- Depth estimation, if hardware permits.
- Additional sensors, if available.
- Human verification.

Clearly distinguish estimated visual severity from actual physical depth.

## 9.6 Model evaluation

Include:
- Precision.
- Recall.
- F1 score.
- mAP@50.
- mAP@50:95.
- Confusion matrix.
- False positives.
- False negatives.
- FPS.
- Inference latency.

Provide a repeatable evaluation process.

---

# 10. GPS, TIME SYNCHRONIZATION AND GEOLOCATION

Develop a reliable GPS integration module.

Cover:
- GPS/GNSS module identification.
- Interface verification.
- UART/USB configuration.
- Baud rate.
- NMEA parsing.
- GPSD, if suitable.
- Latitude.
- Longitude.
- Altitude.
- UTC timestamp.
- Fix status.
- Satellite count.
- HDOP.
- Speed.
- Heading.

## 10.1 Timestamp synchronization

This is mandatory.

Explain how to synchronize:
- Camera frame timestamps.
- System timestamps.
- GPS timestamps.
- Detection event timestamps.

Use UTC internally and convert to local time only for display.

Where possible, use hardware timestamps or a monotonic clock for measuring elapsed time.

## 10.2 Location assignment

For each accepted detection:

- Associate GPS coordinates with the corresponding frame timestamp.
- Interpolate between valid GPS samples when appropriate.
- Record the GPS source and quality.
- Flag invalid or stale coordinates.
- Never silently assign the latest GPS reading if it is unrelated to the frame.

Store:
- Latitude.
- Longitude.
- GPS fix status.
- HDOP.
- Satellite count.
- Position timestamp.
- Location accuracy estimate, if supported.
- Location assignment method.

## 10.3 GPS failure

When GPS is unavailable:
- Continue detecting if possible.
- Store the detection locally.
- Mark the location as unavailable.
- Attempt recovery.
- Associate a location later only when a defensible timestamp-based match is possible.

Do not fabricate GPS coordinates.

---

# 11. EVIDENCE CAPTURE AND EVENT MANAGEMENT

Design a dedicated evidence management system.

For every accepted detection:

1. Capture the best available image.
2. Preserve the original evidence.
3. Generate a compressed display copy.
4. Save image metadata.
5. Calculate a file checksum.
6. Generate a unique evidence ID.
7. Associate the evidence with the detection event.
8. Store locally.
9. Queue it for server upload.

Consider optional:
- Short video clips.
- Multiple viewpoints.
- Before-and-after images.
- Additional sensor readings.

Define:
- Image resolution.
- Format.
- Compression.
- File naming convention.
- Directory structure.
- Retention.
- Maximum storage.
- Cleanup strategy.
- Upload priority.

Ensure that image processing does not overwrite or destroy original evidence.

Include privacy considerations for identifiable faces, vehicle registration plates and bystanders.

---

# 12. EDGE APPLICATION DEVELOPMENT ON JETSON

Design a modular application.

Recommended modules:

1. Camera Manager.
2. Frame Processor.
3. AI Inference Engine.
4. Detection Tracker.
5. Detection Validator.
6. GPS Manager.
7. Time Synchronization Manager.
8. Evidence Manager.
9. Event Manager.
10. Local Database Manager.
11. Upload Queue Manager.
12. Server Communication Manager.
13. Device Health Monitor.
14. Logging Manager.
15. Configuration Manager.

For every module define:

- Purpose.
- Input.
- Output.
- Functions.
- Dependencies.
- Configuration.
- Error handling.
- Test cases.

Create the full project folder structure.

Include:
- main.py.
- Module files.
- requirements.txt.
- Configuration examples.
- Model directory.
- SQL scripts.
- Logging configuration.
- Startup service.
- README.
- Installation scripts.

Design the application for reliable long-running execution.

Explain when to use multiprocessing, multithreading, asynchronous programming or GPU pipelines.

Avoid unnecessary concurrency.

---

# 13. OFFLINE-FIRST DATA STORAGE AND SYNCHRONIZATION

This is a mandatory product requirement.

The vehicle may travel through areas without reliable connectivity.

The system must continue collecting detections even when the server is unavailable.

Implement a persistent upload queue.

Required workflow:

Detection → Local SQLite Transaction → Evidence Saved → Upload Pending → Server Upload → Server Validation → Acknowledgement → Local Record Marked Synced.

Implement:
- Persistent queue.
- Retry mechanism.
- Exponential backoff.
- Idempotency keys.
- Upload acknowledgement.
- Partial upload recovery.
- Image upload tracking.
- Duplicate request protection.
- Storage monitoring.
- Data synchronization status.

A record must not be deleted locally before the server has confirmed successful storage.

Explain how to recover after a sudden power loss.

---

# 14. LOCAL SERVER AND BACKEND

Design a local server architecture.

Evaluate two deployment configurations:

A. Separate computer or mini-PC as the central server.

B. NVIDIA Jetson itself hosting the server for a small single-device deployment.

Compare:
- Performance.
- Cost.
- Storage.
- Maintainability.
- Scalability.
- Network configuration.
- Availability.

Select a recommended configuration.

## Backend responsibilities

- Receive event data.
- Authenticate devices.
- Validate incoming records.
- Receive images.
- Maintain event-to-evidence relationships.
- Manage unique pothole entities.
- Process duplicate observations.
- Maintain verification status.
- Provide dashboard APIs.
- Maintain device health.
- Generate analytics.
- Manage users.
- Record audit history.

Use FastAPI or another justified framework.

Provide actual backend implementation.

---

# 15. DATABASE ARCHITECTURE

Design a relational database with clearly defined relationships.

Evaluate the following entities:

1. Devices.
2. Pothole_Entities.
3. Detection_Events.
4. Detection_Images.
5. GPS_Observations.
6. Model_Versions.
7. Users.
8. Pothole_Status_History.
9. Device_Health_Logs.
10. System_Audit_Logs.
11. Upload_Synchronization_Logs.

For each table specify:
- Primary key.
- Foreign keys.
- Data types.
- Nullability.
- Default values.
- Unique constraints.
- Indexes.
- Relationships.

Define the distinction between:
- A physical pothole.
- A detection event.
- An evidence image.
- A GPS observation.

Avoid unnecessary duplication of data.

Use database migrations and version-controlled schema changes.

## Image storage

Prefer filesystem or object storage for image files, with references in the database.

Define:
- Storage root.
- Folder naming.
- File IDs.
- Database references.
- Access permissions.
- Backup.
- Retention.

Generate:
- ER diagram.
- SQL initialization scripts.
- Migration strategy.
- Sample records.
- Example queries.
- Backup and restore instructions.

---

# 16. API DESIGN AND COMMUNICATION

Design a versioned REST API.

Suggested endpoints:

POST /api/v1/devices/register

POST /api/v1/devices/heartbeat

POST /api/v1/detection-events

POST /api/v1/detection-events/{id}/evidence

POST /api/v1/gps-observations

GET /api/v1/detection-events

GET /api/v1/potholes

GET /api/v1/potholes/{id}

PATCH /api/v1/potholes/{id}/status

GET /api/v1/devices

GET /api/v1/analytics/summary

GET /api/v1/analytics/geo-distribution

GET /api/v1/system/health

For every endpoint define:

- Purpose.
- Method.
- URL.
- Authentication.
- Request headers.
- Request body.
- Response body.
- HTTP status codes.
- Validation.
- Error handling.
- Example requests.
- Example responses.

Use a consistent API schema.

Generate OpenAPI documentation.

Consider batch uploads for unreliable networks and large volumes of events.

Implement secure device authentication and idempotent upload operations.

---

# 17. WEB DASHBOARD AND GIS MAP

Develop a professional, responsive web application.

Use an appropriate frontend stack and a mapping solution such as Leaflet with OpenStreetMap.

The dashboard should be useful for both technical administrators and road maintenance teams.

## 17.1 Main dashboard

Display:
- Total unique potholes.
- Total detection events.
- Verified potholes.
- Unverified potholes.
- Resolved potholes.
- New detections.
- Active devices.
- Offline devices.
- Pending uploads.
- Evidence count.

## 17.2 Interactive map

The map is the primary feature.

Display pothole locations using GPS coordinates.

Implement:
- Marker clustering.
- Marker popups.
- Heatmaps.
- Date filters.
- Geographic filters.
- Device filters.
- Status filters.
- Confidence filters.
- Severity filters, only when available.
- Map bounds filtering.
- Search by pothole ID.
- Search by coordinates.

When a marker is selected, display:
- Pothole ID.
- Evidence image.
- GPS coordinates.
- Detection date.
- Last observed date.
- Confidence.
- Device ID.
- Verification status.
- Severity estimate, if available.
- Number of observations.
- Current status.

Use different marker styles for statuses where useful.

## 17.3 Pothole detail page

Display:
- Evidence gallery.
- Detection history.
- Map location.
- GPS accuracy.
- Device details.
- Model information.
- First and latest observation.
- Verification history.
- Status changes.

## 17.4 Pothole management

Authorized users should be able to:
- Verify detections.
- Reject false positives.
- Merge duplicate pothole records.
- Split incorrectly merged records.
- Mark potholes as resolved.
- Reopen resolved records.
- Add remarks.
- Record maintenance information.
- View the complete audit history.

Do not allow an ordinary user to overwrite original detection evidence.

## 17.5 Analytics

Implement:
- Daily detection counts.
- Monthly trends.
- Geographic density.
- Device performance.
- Verified versus unverified records.
- Resolved versus unresolved potholes.
- Repeat observations.
- Area-wise statistics.
- Detection confidence distribution.

## 17.6 Export and reporting

Support:
- CSV export.
- Excel export.
- PDF reports.
- Image downloads.
- Date-based reports.
- Area-based reports.
- Device-based reports.

Ensure that exported GPS coordinates and evidence references remain linked.

---

# 18. SYSTEM INSTALLATION AND CONFIGURATION

Prepare separate installation guides for:

A. NVIDIA Jetson.

B. Central local server.

C. Database.

D. Backend.

E. Frontend.

F. Dashboard and map services.

G. Network and device communication.

For each provide:

- Required hardware.
- OS version.
- Dependencies.
- Installation commands.
- Configuration.
- Environment variables.
- Folder structure.
- Startup instructions.
- Verification commands.
- Troubleshooting.

Include systemd services for automatic startup and restart where appropriate.

Include configuration backup and recovery.

Do not use Docker by default if it introduces unnecessary complexity on the selected Jetson platform. Evaluate native installation versus containers.

---

# 19. COMPLETE PROJECT IMPLEMENTATION ROADMAP

Develop the product in the following stages.

## Stage 1: Discovery
Hardware inventory, PCB analysis, pinout verification.

## Stage 2: Requirements
SRS, HRS, use cases, acceptance criteria.

## Stage 3: Architecture
System architecture, technology decisions, interfaces.

## Stage 4: Hardware integration
Camera, GPS, PCB, power and communication testing.

## Stage 5: Jetson environment
OS, JetPack, libraries, interfaces and configuration.

## Stage 6: AI model
Dataset, annotation, training, evaluation and optimization.

## Stage 7: Edge application
Camera, inference, GPS, tracking and evidence capture.

## Stage 8: Local storage
SQLite, offline queue and synchronization.

## Stage 9: Server and database
Backend, database schema, authentication and file storage.

## Stage 10: APIs
Data exchange, upload and retrieval.

## Stage 11: Dashboard
Map, evidence, analytics and administration.

## Stage 12: Integration
End-to-end testing across all layers.

## Stage 13: Field trials
Vehicle installation, real-road testing and performance evaluation.

## Stage 14: Production deployment
Security, backup, monitoring, startup and maintenance.

For every stage provide:

1. Objective.
2. Prerequisites.
3. Required hardware.
4. Required software.
5. Installation commands.
6. Configuration.
7. Files to create.
8. Complete source code.
9. Expected output.
10. Testing instructions.
11. Troubleshooting.
12. Completion criteria.
13. Dependencies for the next stage.

Create a dependency-aware project schedule and milestone tracker.

Do not proceed as if a stage is complete until its acceptance criteria are satisfied.

---

# 20. TESTING AND PERFORMANCE VALIDATION

Develop a complete test strategy.

## Hardware tests
- Power.
- Temperature.
- Camera.
- GPS.
- Communication interfaces.
- PCB connectivity.
- Storage.

## AI tests
- Precision.
- Recall.
- mAP.
- False positives.
- False negatives.
- Real-time performance.
- Different weather and lighting conditions.

## GPS tests
- Coordinate accuracy.
- Fix availability.
- Timestamp synchronization.
- Location assignment.
- GPS loss and recovery.

## Software tests
- Unit testing.
- Integration testing.
- API testing.
- Database integrity.
- Frontend testing.
- Security testing.

## Failure tests
- Network disconnection.
- Power loss.
- Jetson reboot.
- Server reboot.
- Database failure.
- Disk full.
- GPS unavailable.
- Camera disconnected.
- Failed image upload.
- Duplicate event submission.

## Field tests

Test with an actual vehicle under different:
- Speeds.
- Lighting conditions.
- Weather conditions.
- Road surfaces.
- GPS signal conditions.

Create measurable acceptance criteria for each category.

Do not claim that the system is production-ready based only on successful execution of the Python detection script.

---

# 21. SECURITY, PRIVACY AND MAINTENANCE

Include:

- Device authentication.
- User authentication.
- Role-based access control.
- HTTPS.
- Secure configuration.
- Secret management.
- API rate limiting.
- Upload validation.
- Database access restrictions.
- Audit logs.
- Backup encryption.
- Data retention.
- Evidence privacy.
- Software updates.
- Model updates.
- Device monitoring.

Consider the possibility of the vehicle being physically accessed by unauthorized people.

Define a practical threat model and mitigation plan.

Include a regular maintenance schedule.

---

# 22. SYSTEM MONITORING AND OBSERVABILITY

Provide a central view of system health.

Monitor:
- Jetson CPU usage.
- GPU usage.
- RAM.
- Temperature.
- Storage.
- Camera status.
- GPS status.
- GPS quality.
- AI inference FPS.
- Inference latency.
- Detection count.
- Upload queue size.
- Server connectivity.
- Database availability.
- Last successful synchronization.
- Software version.
- Model version.

Define device heartbeat frequency and offline detection rules.

Ensure that diagnostic information is available without unnecessarily storing sensitive data.

---

# 23. FUTURE EXPANSION

Design the system to support future capabilities:

- Multiple vehicles.
- Multiple cameras.
- Additional road defects such as cracks and surface damage.
- Pothole severity estimation.
- Road condition heatmaps.
- Maintenance prioritization.
- Integration with municipal GIS systems.
- Mobile dashboard.
- Automated report generation.
- Cloud synchronization.
- Advanced geospatial analytics.
- Historical road-condition comparison.

Clearly separate current scope from future enhancements.

Do not complicate the initial implementation by introducing features that are not immediately necessary.

---

# 24. REQUIRED DOCUMENTATION DELIVERABLES

Generate actual downloadable files, not just text that I must manually copy into Word or Excel.

## DELIVERABLE A: MASTER ENGINEERING DOCUMENT (.DOCX)

Suggested filename:

Pothole_Detection_System_Engineering_Documentation.docx

Include:

1. Cover page.
2. Document control and revision history.
3. Executive summary.
4. Project scope.
5. System requirements.
6. Hardware inventory.
7. PCB analysis.
8. Pinout documentation.
9. Electrical connections.
10. Hardware architecture.
11. Software architecture.
12. Technology stack.
13. AI/ML architecture.
14. GPS integration.
15. Detection tracking.
16. Evidence management.
17. Jetson application.
18. Local storage.
19. Server architecture.
20. Database design.
21. API specifications.
22. Dashboard design.
23. GIS integration.
24. Security.
25. Installation.
26. Implementation roadmap.
27. Testing.
28. Troubleshooting.
29. Deployment.
30. Maintenance.
31. Future enhancements.
32. Glossary.
33. References.
34. Appendices.

Formatting:
- Professional cover page.
- Automatic table of contents.
- Heading styles.
- Page numbering.
- Header and footer.
- Consistent typography.
- Proper tables.
- Code formatting.
- Architecture diagrams.
- Figure numbering.
- Table numbering.
- Cross-references.
- Revision history.

## DELIVERABLE B: MASTER TECHNICAL WORKBOOK (.XLSX)

Suggested filename:

Pothole_Detection_System_Technical_Workbook.xlsx

Create separate worksheets:

1. Project Overview.
2. Scope and Requirements.
3. Hardware BOM.
4. Hardware Inventory.
5. PCB Components.
6. PCB Pinout.
7. Jetson Pin Mapping.
8. Sensor Connections.
9. Wiring Matrix.
10. Power Budget.
11. Software Requirements.
12. Technology Stack.
13. Python Dependencies.
14. Model Configuration.
15. AI Evaluation.
16. GPS Configuration.
17. Project Directory.
18. Database Schema.
19. API Specifications.
20. Device Configuration.
21. Implementation Roadmap.
22. Milestone Tracker.
23. Test Cases.
24. Test Results.
25. Risk Register.
26. Troubleshooting.
27. Maintenance Schedule.
28. Configuration Parameters.
29. Requirement Traceability.

Formatting:
- Professional theme.
- Frozen header rows.
- Filters.
- Appropriate column widths.
- Conditional formatting.
- Dropdowns for status fields.
- Consistent units.
- Formulas where useful.
- Clear legends.
- Hyperlinks to relevant documentation sections.

Include verified information wherever available.

Do not populate unknown hardware specifications with fabricated values.

## DELIVERABLE C: SYSTEM ARCHITECTURE DIAGRAMS

Provide editable source files for:
- System architecture.
- Hardware block diagram.
- Pin connection diagrams.
- Software module diagram.
- Data flow.
- Database ER diagram.
- Deployment diagram.
- Sequence diagrams.

Prefer Mermaid, draw.io-compatible formats or another practical editable format.

## DELIVERABLE D: IMPLEMENTATION SOURCE CODE

Provide a complete modular codebase with:

- Jetson application.
- Camera manager.
- GPS reader.
- AI detection engine.
- Tracking engine.
- Evidence manager.
- SQLite storage.
- Synchronization manager.
- Backend API.
- Server database.
- Image storage.
- Dashboard.
- Interactive map.
- Analytics.
- Configuration.
- Logging.
- Tests.
- Deployment files.

Include:
- README.md.
- requirements.txt.
- .env.example.
- SQL schema.
- Database migrations.
- Installation scripts.
- Startup services.
- API documentation.
- Test instructions.

Provide actual runnable files.

## DELIVERABLE E: PROJECT EXECUTION GUIDE

Create a separate quick-start and deployment guide explaining:

- What to install first.
- Which hardware to connect.
- How to test every component.
- How to start the Jetson program.
- How to start the server.
- How to initialize the database.
- How to open the dashboard.
- How to verify a detection.
- How to recover after failure.
- How to perform a complete production deployment.

A person with basic Linux and programming knowledge should be able to follow this guide.

---

# 25. DOCUMENT AND SOURCE CODE QUALITY CONTROL

Before delivering any file:

1. Check that all sections are present.
2. Check that tables are readable.
3. Check that diagrams are consistent.
4. Check that no information is cut off.
5. Check that page numbering and contents are correct.
6. Check that the Excel workbook has usable column widths and filters.
7. Check that formulas work.
8. Check that file names are meaningful.
9. Check that references are valid.
10. Check that the code has no obvious missing imports or undefined variables.
11. Run available automated tests.
12. Clearly identify code that has not been executed on actual hardware.

Never claim hardware validation without actually testing the hardware.

---

# 26. DEVELOPMENT WORKFLOW AND RESPONSE FORMAT

Work in controlled development stages.

At the end of every stage provide:

### A. Work completed
What has been designed, implemented or verified.

### B. Engineering decisions
Technologies and architectural choices with reasons.

### C. Files created or updated
Exact file names and their purpose.

### D. Hardware/software dependencies
What is required before the next stage.

### E. Testing
Commands, expected outputs and test results.

### F. Open issues
Unknowns, risks and pending decisions.

### G. Next implementation stage
The exact next task.

Maintain a project status register:

| ID | Task | Status | Dependency | Evidence | Remarks |

Use these status values:
- Not Started.
- In Progress.
- Blocked.
- Implemented.
- Tested.
- Verified.

Do not mark Implemented, Tested and Verified as interchangeable statuses.

Maintain a decision log and a list of unresolved issues throughout the project.

---

# 27. FIRST RESPONSE: WHAT YOU MUST DO NOW

Start with the following tasks only.

**Task 1:** Examine all supplied project files and hardware images.

**Task 2:** Identify the exact Jetson model and PCB components to the extent supported by evidence.

**Task 3:** Create the preliminary hardware inventory and PCB pinout report.

**Task 4:** Identify missing hardware specifications and compatibility risks.

**Task 5:** Explain the proposed three-layer architecture:

- Edge computing device.
- Local central server.
- Web dashboard.

**Task 6:** Identify which components and decisions need my approval.

**Task 7:** Ask only the essential questions that cannot be answered from supplied materials.

Do not generate a final wiring diagram with unverified connections.

Do not begin the full implementation until the essential hardware and architecture decisions are resolved.

After discovery, proceed to requirements, architecture, documentation and implementation in the specified order.

---

# FINAL PRODUCT DEFINITION

The finished product must provide this complete workflow:

CAMERA
    ↓
NVIDIA JETSON
    ↓
REAL-TIME AI POTHOLE DETECTION
    ↓
DETECTION TRACKING AND VALIDATION
    ↓
GPS AND TIMESTAMP ASSOCIATION
    ↓
IMAGE AND EVIDENCE CAPTURE
    ↓
LOCAL PERSISTENT STORAGE
    ↓
OFFLINE-FIRST DATA SYNCHRONIZATION
    ↓
LOCAL CENTRAL SERVER
    ↓
DATABASE + EVIDENCE STORAGE
    ↓
BACKEND REST API
    ↓
WEB DASHBOARD
    ↓
INTERACTIVE MAP + IMAGES + ANALYTICS
    ↓
POTHOLE VERIFICATION AND STATUS MANAGEMENT

The ultimate goal is not to produce a demonstration script.

The ultimate goal is to deliver a complete, reliable, maintainable and expandable engineering product, covering everything from physical PCB pin connections to the final interactive GIS dashboard.

Take responsibility for technical consistency across the entire product.

Begin with Phase Zero: Project Discovery and Hardware Inventory.