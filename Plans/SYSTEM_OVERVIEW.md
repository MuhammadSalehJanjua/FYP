# Chapter 3 — System Overview

This chapter explains how the whole system of our FYP "Cryptojacking Detection Using Machine Learning" works from backend, frontend, monitoring agent, and machine learning perspectives. Since our platform detects cryptojacking activity from system metrics and process behavior, we have a FastAPI backend that loads trained ML models (XGBoost and Random Forest), a React frontend dashboard, a Windows monitoring agent (.exe), and real-time VirusTotal integration for process validation.

---

## 3.1 Architectural Design

### 3.1.1 High Level Overview

Our system is divided into four main layers:

1. **Frontend (React Web Application)**
   - Allows users to register, login, view real-time system metrics, and manage alerts
   - Provides dashboard with live charts (CPU, Memory, Network)
   - Displays alerts with confidence scores and suspicious processes
   - Communicates with backend through REST APIs
   - Cyber-security themed UI with neon green aesthetics

2. **Backend (FastAPI)**
   - Loads two ML models (`xgboost.pkl` and `random_forest.pkl`) using joblib
   - Provides authentication API (JWT-based, with API keys)
   - Metrics batch processing endpoint (`/api/metrics/batch`)
   - Integrates with VirusTotal API for process hash verification
   - Stores user data, metrics, and alerts in memory (mock database)
   - Generates cryptojacking alerts based on ML inference

3. **Monitoring Agent (Windows .exe)**
   - Runs as background service on user's system
   - Collects CPU, Memory, Network metrics every 5 seconds
   - Filters processes (only >5% CPU or Memory usage)
   - Calculates SHA256 hashes of executable files
   - Stores metrics locally in JSON (5-minute rolling window)
   - Sends batch updates to backend every 30 seconds

4. **External Services**
   - **VirusTotal API**: Validates suspicious process hashes
   - **MalwareBazaar API**: Additional malware verification (optional)

**High-Level Architecture Diagram:**

```plantuml
@startuml
!define RECTANGLE class

skinparam rectangle {
    BackgroundColor<<frontend>> #00ff88
    BackgroundColor<<backend>> #00d4ff
    BackgroundColor<<agent>> #ffaa00
    BackgroundColor<<external>> #ff3366
    BorderColor #0a0e1a
    FontColor #0a0e1a
}

rectangle "User's Browser" as browser #ccffcc
rectangle "React Frontend\n(Port 3000)" as frontend <<frontend>>
rectangle "FastAPI Backend\n(Port 8000)" as backend <<backend>>
rectangle "Monitoring Agent\n(Windows .exe)" as agent <<agent>>
rectangle "VirusTotal API" as vt <<external>>
rectangle "ML Models\n(XGBoost, RF)" as ml #ddddff
database "Mock Database\n(In-Memory)" as db #ffffcc

browser --> frontend : HTTPS
frontend --> backend : REST API\n(JWT Auth)
agent --> backend : POST /metrics/batch\n(API Key Auth)
backend --> vt : Check Process Hashes
backend --> ml : Inference
backend --> db : Store Data

note right of agent
  Collects every 5s:
  - CPU, Memory, Network
  - Processes (>5% usage)
  - SHA256 hashes
  Stores in JSON locally
end note

note right of backend
  Receives batch metrics
  Checks VirusTotal
  Runs ML inference
  Generates alerts
end note

@enduml
```

---

### 3.1.2 Workflow Overview

**User Registration & System Setup:**

1. User registers on web application
2. Backend generates API key and System ID
3. User downloads monitoring agent (.exe)
4. User configures agent with System ID and API Key
5. Agent starts collecting metrics automatically

**Real-Time Monitoring & Detection:**

1. Agent collects system metrics every 5 seconds
2. Agent filters high-resource processes (>5% CPU/Memory)
3. Agent calculates SHA256 hash for each process executable
4. Metrics stored locally in JSON (rolling 5-minute window)
5. Every 30 seconds, agent sends batch (6 entries) to backend
6. Backend validates API key and system ownership
7. Backend checks suspicious process hashes on VirusTotal
8. Backend performs ML inference (XGBoost model)
9. If cryptojacking detected:
   - Alert generated with confidence score
   - Frontend notified via API polling
   - User sees alert in dashboard
10. User can view real-time charts and alert history

**Workflow Diagram:**

```plantuml
@startuml
skinparam activityBackgroundColor #1a1f2e
skinparam activityBorderColor #00ff88
skinparam activityFontColor #e8f4f8
skinparam activityDiamondBackgroundColor #131822
skinparam activityDiamondBorderColor #00ff88

start

:User Registers;
:Backend Generates\nAPI Key + System ID;
:User Downloads Agent;
:Agent Configured;

fork
  :Agent Collects Metrics\n(Every 5s);
  :Filter Processes\n(>5% CPU/RAM);
  :Calculate SHA256 Hashes;
  :Store in JSON\n(60-entry window);
  
  if (30 seconds elapsed?) then (yes)
    :Send Batch\n(6 entries);
  else (no)
    :Continue collecting;
  endif
fork again
  :Backend Receives Batch;
  :Verify API Key;
  
  if (Valid?) then (yes)
    :Check Processes\non VirusTotal;
    :Run ML Inference;
    
    if (Cryptojacking\nDetected?) then (yes)
      :Generate Alert;
      :Store Alert;
      :Notify Frontend;
    else (no)
      :Store Metrics Only;
    endif
  else (no)
    :Return 401 Error;
  endif
end fork

:User Views Dashboard;
:See Real-Time Charts;
:Check Alerts;

stop

@enduml
```

---

## 3.2 Data Design

### 3.2.1 Entity Relationship Diagram (ERD)

Since we're using mock in-memory storage currently, here's the conceptual ERD:

```plantuml
@startuml
!define TABLE(x) class x << (T,#00ff88) >>
!define PK(x) <u>x</u>
!define FK(x) <i>x</i>

skinparam class {
    BackgroundColor #131822
    BorderColor #00ff88
    ArrowColor #00ff88
    FontColor #e8f4f8
}

TABLE(User) {
    PK(email) : string
    full_name : string
    hashed_password : string
    system_id : string
    api_key : string {unique}
    created_at : datetime
}

TABLE(MonitoredSystem) {
    PK(system_id) : string
    system_name : string
    system_description : string
    FK(owner_email) : string
    status : enum(online, offline)
    created_at : datetime
    last_seen : datetime
    device_info : json
}

TABLE(SystemMetrics) {
    PK(id) : int
    FK(system_id) : string
    timestamp : datetime
    cpu : json
    memory : json
    network : json
    processes : json[]
    created_at : datetime
}

TABLE(Alert) {
    PK(alert_id) : int
    FK(system_id) : string
    timestamp : datetime
    alert_type : string
    confidence : float
    metrics : json
    suspicious_processes : string[]
    virustotal_results : json[]
    status : enum(unread, acknowledged)
}

TABLE(Report) {
    PK(report_id) : int
    FK(system_id) : string
    start_date : date
    end_date : date
    metrics : json
    format : enum(pdf, csv)
    status : enum(pending, completed)
    created_at : datetime
}

User "1" --o "1" MonitoredSystem : owns
MonitoredSystem "1" --o "*" SystemMetrics : generates
MonitoredSystem "1" --o "*" Alert : triggers
MonitoredSystem "1" --o "*" Report : produces

@enduml
```

---

### 3.2.2 Data Flow Diagram

```plantuml
@startuml
skinparam rectangle {
    BackgroundColor #131822
    BorderColor #00ff88
    FontColor #e8f4f8
}
skinparam database {
    BackgroundColor #1a1f2e
    BorderColor #00d4ff
}

rectangle "Monitoring Agent" as agent
rectangle "Backend API" as backend
database "Metrics Storage\n(JSON)" as json_storage
database "Mock Database\n(Memory)" as mock_db
rectangle "VirusTotal API" as vt
rectangle "ML Models" as ml
rectangle "Frontend Dashboard" as frontend

agent --> json_storage : 1. Store metrics\nlocally (JSON)
agent --> backend : 2. Send batch\n(API Key)
backend --> mock_db : 3. Store metrics
backend --> vt : 4. Check hashes
backend --> ml : 5. Inference
backend --> mock_db : 6. Store alerts
frontend --> backend : 7. Fetch data\n(JWT)
backend --> frontend : 8. Return\ncharts + alerts

note left of json_storage
  Rolling window:
  - 60 entries max
  - 5-minute history
  - One file per day
end note

note right of backend
  Process flow:
  1. Validate API key
  2. Check VT for malware
  3. Run ML model
  4. Generate alerts
  5. Update system status
end note

@enduml
```

---

## 3.3 Domain Model

### 3.3.1 Class Diagram

```plantuml
@startuml
skinparam class {
    BackgroundColor #131822
    BorderColor #00ff88
    FontColor #e8f4f8
    ArrowColor #00d4ff
}

class User {
    - email: string
    - full_name: string
    - hashed_password: string
    - system_id: string
    - api_key: string
    - created_at: datetime
    + register()
    + login()
    + get_profile()
}

class MonitoredSystem {
    - system_id: string
    - system_name: string
    - system_description: string
    - owner_email: string
    - status: SystemStatus
    - device_info: dict
    + get_metrics()
    + get_alerts()
    + update_status()
}

enum SystemStatus {
    ONLINE
    OFFLINE
}

class MetricsBatch {
    - system_id: string
    - metrics: Metric[]
    + validate()
    + process()
}

class Metric {
    - timestamp: datetime
    - cpu: CPUMetrics
    - memory: MemoryMetrics
    - network: NetworkMetrics
    - processes: Process[]
    + to_dict()
}

class Process {
    - pid: int
    - name: string
    - cpu_percent: float
    - memory_percent: float
    - exe_path: string
    - exe_hash: string
    + is_suspicious()
}

class Alert {
    - alert_id: int
    - system_id: string
    - timestamp: datetime
    - alert_type: string
    - confidence: float
    - suspicious_processes: string[]
    - virustotal_results: dict[]
    - status: AlertStatus
    + acknowledge()
    + get_details()
}

enum AlertStatus {
    UNREAD
    ACKNOWLEDGED
    DISMISSED
}

class MLModel {
    - model_type: string
    - model: object
    + load_model()
    + predict(metrics)
}

class VirusTotalClient {
    - api_key: string
    + check_hash(hash)
    + get_file_report(hash)
}

User "1" --> "1" MonitoredSystem : owns
MonitoredSystem "1" --> "*" MetricsBatch : receives
MetricsBatch "1" --> "*" Metric : contains
Metric "1" --> "*" Process : includes
MonitoredSystem "1" --> "*" Alert : generates
MLModel ..> Metric : analyzes
VirusTotalClient ..> Process : validates

@enduml
```

---

### 3.3.2 Activity Diagram - Alert Generation Process

```plantuml
@startuml
skinparam activityBackgroundColor #1a1f2e
skinparam activityBorderColor #00ff88
skinparam activityFontColor #e8f4f8

start

:Receive Metrics Batch;

partition "Validation" {
    :Verify API Key;
    if (Valid?) then (yes)
        :Extract System ID;
    else (no)
        :Return 401 Error;
        stop
    endif
}

partition "Process Analysis" {
    :Filter Processes\n(>5% CPU/Memory);
    
    fork
        :Calculate SHA256 Hashes;
        :Check on VirusTotal;
        if (Malware Detected?) then (yes)
            :Mark as High Threat;
        else (no)
            :Mark as Unknown;
        endif
    fork again
        :Extract CPU Usage;
        :Extract Memory Usage;
        :Count High-CPU Processes;
    end fork
}

partition "ML Inference" {
    :Prepare Feature Vector;
    :Run XGBoost Model;
    :Calculate Confidence Score;
    
    if (Cryptojacking\nDetected?) then (yes)
        if (VirusTotal\nConfirmed?) then (yes)
            :Set Confidence = 95%;
        else (no)
            :Set Confidence = 75%;
        endif
        :Generate Alert;
        :Store Alert in DB;
        :Add to Response;
    else (no)
        :No Alert;
    endif
}

partition "Response" {
    :Store Metrics;
    :Update System Status;
    :Return Success + Alerts;
}

stop

@enduml
```

---

### 3.3.3 State Transition Diagram - System Status

```plantuml
@startuml
skinparam state {
    BackgroundColor #131822
    BorderColor #00ff88
    FontColor #e8f4f8
    ArrowColor #00d4ff
}

[*] --> Offline : System\nRegistered

Offline --> Online : Agent\nSends Metrics
Online --> Offline : No Metrics\nfor 5 minutes

Online --> Detecting : High CPU\nDetected
Detecting --> Alerted : Cryptojacking\nConfirmed
Alerted --> Online : Alert\nAcknowledged

Alerted --> Offline : Agent\nStopped

Online --> [*] : System\nDeleted
Offline --> [*] : System\nDeleted

note right of Online
  System is actively
  sending metrics
  every 30 seconds
end note

note right of Detecting
  ML model analyzing
  metrics and processes
end note

note right of Alerted
  Alert generated
  User notified
end note

@enduml
```

---

### 3.3.4 Sequence Diagram - Metric Processing

```plantuml
@startuml
skinparam sequence {
    ParticipantBackgroundColor #131822
    ParticipantBorderColor #00ff88
    ParticipantFontColor #e8f4f8
    ArrowColor #00d4ff
    LifeLineBorderColor #00ff88
}

actor User
participant "Monitoring\nAgent" as Agent
participant "Backend\nAPI" as Backend
participant "VirusTotal\nAPI" as VT
participant "ML Model" as ML
participant "Mock\nDatabase" as DB
participant "Frontend\nDashboard" as Frontend

User -> Agent : Configure Agent\n(System ID, API Key)
activate Agent

loop Every 5 seconds
    Agent -> Agent : Collect Metrics
    Agent -> Agent : Filter Processes\n(>5% CPU/RAM)
    Agent -> Agent : Calculate Hashes
    Agent -> Agent : Store in JSON
end

alt Every 30 seconds
    Agent -> Backend : POST /metrics/batch\n(6 entries, API Key)
    activate Backend
    
    Backend -> Backend : Verify API Key
    
    loop For each process
        Backend -> VT : Check Hash
        activate VT
        VT --> Backend : Threat Report
        deactivate VT
    end
    
    Backend -> ML : Run Inference\n(metrics + processes)
    activate ML
    ML --> Backend : Prediction +\nConfidence
    deactivate ML
    
    alt Cryptojacking Detected
        Backend -> DB : Store Alert
        activate DB
        DB --> Backend : Alert Saved
        deactivate DB
    end
    
    Backend -> DB : Store Metrics
    Backend --> Agent : Success +\nAlerts[]
    deactivate Backend
    
    alt Alert Generated
        Agent -> User : Show Notification
    end
end

User -> Frontend : Login
activate Frontend
Frontend -> Backend : GET /alerts
Backend -> DB : Fetch Alerts
DB --> Backend : Alert List
Backend --> Frontend : JSON Response
Frontend --> User : Display Alerts\n+ Charts
deactivate Frontend

deactivate Agent

@enduml
```

---

### 3.3.5 Component Diagram

```plantuml
@startuml
skinparam component {
    BackgroundColor #131822
    BorderColor #00ff88
    FontColor #e8f4f8
}
skinparam interface {
    BackgroundColor #00d4ff
    BorderColor #00d4ff
}

package "Frontend (React)" {
    component [Authentication\nComponents] as AuthComp
    component [Dashboard\nComponents] as DashComp
    component [Monitoring\nComponents] as MonComp
    component [Alerts\nComponents] as AlertComp
    component [Reports\nComponents] as ReportComp
    
    interface "Auth Context" as AuthCtx
    interface "API Service" as APIService
    
    AuthComp --> AuthCtx
    DashComp --> AuthCtx
    MonComp --> APIService
    AlertComp --> APIService
    ReportComp --> APIService
}

package "Backend (FastAPI)" {
    component [Auth Routes] as AuthRoutes
    component [Metrics Routes] as MetricRoutes
    component [Alerts Routes] as AlertRoutes
    component [Systems Routes] as SysRoutes
    component [Reports Routes] as ReportRoutes
    
    interface "JWT Auth" as JWT
    interface "API Key Auth" as APIKey
    
    AuthRoutes --> JWT
    MetricRoutes --> APIKey
    AlertRoutes --> JWT
}

package "ML Module" {
    component [XGBoost Model] as XGB
    component [Random Forest] as RF
    component [Feature Extractor] as FE
    
    MetricRoutes --> FE
    FE --> XGB
    FE --> RF
}

package "External Services" {
    component [VirusTotal Client] as VTClient
    component [MalwareBazaar Client] as MBClient
    
    MetricRoutes --> VTClient
    MetricRoutes --> MBClient
}

package "Monitoring Agent" {
    component [Metrics Collector] as Collector
    component [Process Filter] as Filter
    component [JSON Storage] as JSONStore
    component [API Client] as AgentAPI
    
    Collector --> Filter
    Filter --> JSONStore
    JSONStore --> AgentAPI
}

package "Data Layer" {
    database "Mock Database\n(In-Memory)" as MockDB {
        component [Users]
        component [Systems]
        component [Metrics]
        component [Alerts]
    }
}

APIService --> AuthRoutes : REST API
APIService --> MetricRoutes
APIService --> AlertRoutes
APIService --> SysRoutes
APIService --> ReportRoutes

AgentAPI --> MetricRoutes : POST /batch

AuthRoutes --> MockDB
MetricRoutes --> MockDB
AlertRoutes --> MockDB
SysRoutes --> MockDB

@enduml
```

---

## 3.4 Mockups

### 3.4.1 User Login Page

The login page features a cyber-security themed dark design with neon green accents:

![Login Page](file:///C:/Users/muham/.gemini/antigravity/brain/ad4f98c8-a174-4b7f-83e8-a852e1108155/login_page_1765430697290.png)

**Key Features:**
- Dark background (#0a0e1a) with cyber theme
- Neon green primary color (#00ff88)
- Email and password fields
- JWT-based authentication
- Glowing border effects on focus

---

### 3.4.2 User Registration Page

The registration page follows the same cyber-security aesthetic:

![Registration Page](file:///C:/Users/muham/.gemini/antigravity/brain/ad4f98c8-a174-4b7f-83e8-a852e1108155/register_page_1765430715231.png)

**Key Features:**
- Full name, email, and password fields
- Password confirmation validation
- **No role selection** - standalone mode (all users are standard users)
- After successful registration:
  - System ID generated (`SYS-XXXXXXXX`)
  - API key generated (32-byte URL-safe token)
  - User shown both credentials (API key shown only once!)
  - Prompted to download monitoring agent

---

### 3.4.3 Reports Page

The reports page allows users to generate and manage system reports:

![Reports Page](file:///C:/Users/muham/.gemini/antigravity/brain/ad4f98c8-a174-4b7f-83e8-a852e1108155/reports_page_error_1765430662164.png)

**Key Features:**
- Report generation form with:
  - Date range selection (start/end date)
  - Metric selection (CPU, Memory, Network)
  - Format selection (PDF/CSV)
- Report cards showing:
  - Report number
  - Creation date
  - Status badge  
  - Period covered
  - Metrics included
  - Download button
- Statistics showing total reports and completed count

---

### 3.4.4 Dashboard - Hero Section

The main dashboard displays the user's system status with a hero section:

**Features:**
- Large system name display with glowing effect
- System ID in monospace font
- Animated status indicator (● ONLINE/OFFLINE) with pulsing dot
- Quick stats cards:
  - Active Alerts count (red pulse if > 0)
  - Current CPU usage percentage
  - Current Memory usage percentage
- Quick action buttons:
  - View Live Monitoring
  - View All Alerts
  - Generate Report

---

### 3.4.5 Real-Time Monitoring Page

The monitoring page shows live charts with auto-refresh every 5 seconds:

**Charts Included:**
1. **CPU Usage** (Area chart)
   - Real-time CPU percentage
   - Color-coded by usage level
   - Smooth gradient fill

2. **Memory Usage** (Area chart)
   - Real-time memory percentage
   - Visual memory consumption tracking

3. **Network Traffic** (Line chart)
   - Bytes sent/received over time
   - Dual-line chart for upload/download

**Status Cards:**
- Current CPU percentage with progress bar
- Current Memory percentage with progress bar
- Network I/O statistics
- System status (online/offline)
- Last update timestamp

**Alerts Table:**
- Recent cryptojacking alerts for this system
- Alert type, timestamp, confidence score
- Suspicious processes list
- VirusTotal results (if malware detected)

---

### 3.4.6 Alerts Management Page

Comprehensive alert management interface:

**Statistics Section:**
- Total alerts count
- Unread alerts (red)
- Acknowledged alerts (green)
- Pie chart visualization of alert distribution

**Filtering & Search:**
- Filter buttons: [All] [Unread] [Acknowledged]
- Search bar for filtering by system ID or alert type

**Alerts Table:**
| Column | Description |
|--------|-------------|
| Type | Alert icon + type (Cryptojacking/Suspicious/High CPU) |
| System | System ID |
| Timestamp | When alert was generated |
| Confidence | ML confidence score (High/Medium/Low) |
| Processes | Suspicious process names |
| Metrics | CPU% and Memory% at time of alert |
| VirusTotal | Malware detection results (positives/total) |
| Status | Unread/Acknowledged badge |
| Actions | Acknowledge button, View details |

**Auto-Refresh:**
- Page refreshes every 10 seconds
- Real-time alert updates

---

### 3.4.7 Monitoring Agent Console

When the agent runs in the background:

```
============================================================
   CRYPTODETECT MONITORING AGENT
   Version 2.0 - Enhanced Edition
============================================================

🛡️  CryptoDetect Agent Started
   System ID: SYS-A1B2C3D4
   Backend: http://localhost:8000
   Interval: 5s
   Batch: Every 30s
   Rolling Window: 60 entries (300s)
============================================================

[10:23:45] Entry 1 | CPU: 45.2% | MEM: 62.5% | Processes: 8
[10:23:50] Entry 2 | CPU: 47.1% | MEM: 63.2% | Processes: 7
[10:23:55] Entry 3 | CPU: 85.3% | MEM: 75.8% | Processes: 10
[10:24:00] Entry 4 | CPU: 88.1% | MEM: 78.2% | Processes: 12
[10:24:05] Entry 5 | CPU: 89.5% | MEM: 79.1% | Processes: 13
[10:24:10] Entry 6 | CPU: 87.2% | MEM: 77.5% | Processes: 11
✓ Sent 6 metrics | Status: success

============================================================
🚨 CRYPTOJACKING ALERT!
   Confidence: 95.0%
   Suspicious Processes: suspicious.exe, miner.exe
   Timestamp: 2024-12-11T10:24:10
   VirusTotal: 8/63 engines detected malware
============================================================
```

**Agent Functionality:**
- Collects metrics every 5 seconds
- Filters processes (only >5% CPU or Memory)
- Calculates SHA256 hashes
- Stores locally in JSON files
- Sends batches every 30 seconds
- Displays alerts in console
- Can show Windows notifications

---

### 3.4.8 API Key Modal (After Registration)

After successful registration, users see this modal:

```
┌─────────────────────────────────────────┐
│  🎉 Registration Successful!            │
├─────────────────────────────────────────┤
│                                         │
│  Your System ID:                        │
│  ┌───────────────────────┐  📋 Copy    │
│  │ SYS-A1B2C3D4          │             │
│  └───────────────────────┘              │
│                                         │
│  Your API Key:                          │
│  ┌───────────────────────┐  📋 Copy    │
│  │ k7xQm2pL9vN...        │             │
│  └───────────────────────┘              │
│                                         │
│  ⚠️ IMPORTANT: Save this information!   │
│  You won't see the API key again.      │
│                                         │
│  Next Steps:                            │
│  1. Download Agent.exe below            │
│  2. Run the installer                   │
│  3. Enter System ID and API Key         │
│  4. Agent starts automatically          │
│                                         │
│  [📥 Download Agent]  [Continue →]      │
└─────────────────────────────────────────┘
```

**Important Notes:**
- API key is shown only once for security
- Users must copy both System ID and API Key
- Agent configuration requires these credentials
- System starts in "offline" status until agent connects

---

## 3.5 Technology Stack

### Frontend
- **Framework:** React 19
- **Routing:** React Router DOM v6
- **Charts:** Recharts (Pie, Bar, Area, Line charts)
- **HTTP Client:** Axios with interceptors
- **State Management:** Context API
- **Styling:** Vanilla CSS with cyber-security theme
- **Colors:** Neon green (#00ff88), dark backgrounds (#0a0e1a)

### Backend
- **Framework:** FastAPI
- **Authentication:** JWT (python-jose) + API Keys
- **Password Hashing:** bcrypt via passlib
- **ML Framework:** scikit-learn, XGBoost
- **Model Persistence:** joblib
- **External APIs:** VirusTotal, MalwareBazaar
- **CORS:** FastAPI CORS middleware

### Monitoring Agent
- **Language:** Python 3.10+
- **System Metrics:** psutil
- **HTTP Client:** requests
- **Hashing:** hashlib (SHA256)
- **Storage:** JSON files
- **Packaging:** PyInstaller (Windows .exe)

### ML Models
- **Algorithms:** XGBoost, Random Forest
- **Training:** scikit-learn pipeline
- **Features:** CPU%, Memory%, Process counts, Network I/O
- **Confidence Scoring:** 0.0 - 1.0

---

***End of Chapter 3***
