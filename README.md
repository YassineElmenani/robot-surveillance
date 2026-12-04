# robot-surveillance
Autonomous mobile surveillance robot using Raspberry Pi, computer vision and web supervision
# Autonomous Mobile Surveillance Robot

## 1. Project Overview

This project aims to develop an autonomous mobile surveillance robot capable of patrolling a predefined area, avoiding obstacles, detecting humans using computer vision, and providing remote monitoring through a web dashboard.

The system uses a Raspberry Pi 4 as its central processing unit, with Python as the main programming language.

### Main Features

- Autonomous navigation and predefined patrol.
- Obstacle detection and avoidance using ultrasonic sensors.
- Camera image and video acquisition.
- Human detection using a pretrained AI model.
- Event recording using SQLite.
- Web-based supervision and alerts.

**Hardware limitation:** PIR sensors are not available in the current prototype, so PIR-based movement detection is not implemented.

## 2. Technologies

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Raspberry Pi OS | Operating system |
| GPIO Zero | Hardware and GPIO control |
| Picamera2 | Camera acquisition |
| OpenCV | Image processing |
| Pretrained AI Model | Human detection |
| Flask | Web backend and API |
| HTML / CSS / JavaScript | Dashboard interface |
| SQLite | Event database |
| Git / GitHub | Source-code management |

## 3. Repository Structure

Each team member must develop their work inside the folder assigned to their responsibility.

```text
robot-surveillance/
│
├── README.md
├── .gitignore
│
├── hardware/       # Person 1
├── navigation/     # Person 2
├── camera/         # Person 3
├── vision/         # Person 4
│
└── web/            # Person 5
    ├── templates/
    └── static/
        ├── css/
        └── js/
```

Members can organize additional files and subfolders inside their assigned folders according to their implementation needs.

## 4. Team Responsibilities

### Person 1 — Hardware and Assembly

**Folder:** `hardware/`

- Chassis and component assembly.
- Motor installation.
- Power supply preparation.
- General wiring and electrical connections.
- Hardware documentation and wiring diagrams.

### Person 2 — Navigation and Obstacle Avoidance

**Folder:** `navigation/`

- Ultrasonic sensor configuration.
- Distance measurement.
- Obstacle detection and avoidance.
- Autonomous navigation and patrol.
- Motor control and movement functions.
- Integration and testing of the navigation module.

### Person 3 — Raspberry Pi and Camera

**Folder:** `camera/`

- Raspberry Pi OS and Linux configuration.
- Python environment preparation.
- Camera configuration using Picamera2.
- Image and video acquisition.
- Integration of the human-detection module into the camera pipeline.
- Testing camera acquisition and detection integration on Raspberry Pi.

### Person 4 — Computer Vision and Human Detection

**Folder:** `vision/`

- Selection of a suitable pretrained model.
- Preparation and testing of the human-detection module.
- Image processing using OpenCV.
- Human detection.
- Bounding boxes and confidence scores.
- Providing the detection module to Person 3 for integration.

### Person 5 — Dashboard, Alerts and Supervision

**Folder:** `web/`

- Dashboard development using HTML, CSS and JavaScript.
- Flask backend and REST API development.
- SQLite database management.
- Displaying robot status and detection results.
- Event history and alerts.
- Preparing interfaces for communication with the navigation, camera and vision modules.

## 5. Development Environment

### Requirements

- Python 3
- Git
- Visual Studio Code (recommended)
- Raspberry Pi 4 for hardware integration.

### Clone the Repository

```bash
git clone <REPOSITORY_URL>
cd robot-surveillance
```

### Create a Virtual Environment

**Windows:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / Raspberry Pi:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Dependencies will be documented as the modules are developed. Hardware-specific libraries should be installed on Raspberry Pi OS.

## 6. Git Collaboration Workflow

The project uses a shared GitHub repository with a separate development branch for each team member.

### Branch Organization

| Member | Branch |
|---|---|
| Person 1 | `feature/hardware` |
| Person 2 | `feature/navigation` |
| Person 3 | `feature/camera` |
| Person 4 and Person 5 | `feature/vision-dashboard` |
| Main | Stable integrated project |

### Development Workflow

1. Clone the shared repository.
2. Create or switch to your assigned branch.
3. Develop your module inside your assigned folder.
4. Commit your changes regularly.
5. Push your branch to GitHub.
6. Create a Pull Request to merge your changes into `main`.
7. Review and test changes before merging.

### Basic Git Commands

Clone the repository:

```bash
git clone <REPOSITORY_URL>
cd robot-surveillance
```

Create your branch:

```bash
git switch -c feature/your-branch
```

Commit your work:

```bash
git add <your-folder>
git commit -m "Describe your changes"
```

Push your branch:

```bash
git push -u origin feature/your-branch
```

To update your branch with the latest changes from main:

```bash
git switch main
git pull origin main
git switch feature/your-branch
git merge main
```

**Important:** Do not push development changes directly to `main`. Each member should work on their assigned branch and use Pull Requests for integration.

### Basic Git Commands

Get the latest changes:

```bash
git pull origin main
```

Add your own module:

```bash
git add <your-folder>
```

Commit your changes:

```bash
git commit -m "Add your module"
```

Push to GitHub:

```bash
git push origin main
```

**Important:** Members should avoid modifying other members' folders without coordination. Since the team uses one shared branch, coordinate pushes and pull the latest changes before uploading your work.

## 7. Module Integration

Integration is coordinated between the members responsible for the related modules.

- **Person 2 and Person 5:** Coordinate the navigation/API interface. Person 2 handles integration and testing within the navigation module, while Person 5 provides the Flask API and dashboard.
- **Person 3 and Person 4:** Person 4 provides the tested human-detection module. Person 3 integrates it into the camera pipeline and tests it on Raspberry Pi.
- **Person 5:** Connects the dashboard to the information provided by the other modules.
- **All members:** Participate in final integration and system testing.

## 8. Testing and Validation

Each member must test their own module before integration.

The team will then verify:

- Autonomous navigation and obstacle avoidance.
- Camera acquisition.
- Human detection.
- Dashboard status updates.
- Event recording in SQLite.
- Alert generation.
- Communication between modules.
- Overall system operation on Raspberry Pi.

---

**Project:** Autonomous Mobile Surveillance Robot  
**Platform:** Raspberry Pi 4  
**Main Language:** Python