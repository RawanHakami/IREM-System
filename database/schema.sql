-- IREM System - SQLite tables (created automatically on the first run)

CREATE TABLE IF NOT EXISTS CameraSystem (
    cameraID  INTEGER PRIMARY KEY,
    location  TEXT,
    status    TEXT,                       -- Connected / Not connected
    timestamp TEXT
);

CREATE TABLE IF NOT EXISTS TrafficData (     -- FR8: every analyzed image
    dataID          INTEGER PRIMARY KEY AUTOINCREMENT,
    cameraID        INTEGER NOT NULL REFERENCES CameraSystem(cameraID),
    vehicleCount    INTEGER,
    congestionLevel TEXT,                 -- Congested / Not Congested
    location        TEXT,
    timestamp       TEXT
);

CREATE TABLE IF NOT EXISTS Barrier (
    barrierID     INTEGER PRIMARY KEY,
    location      TEXT,
    currentStatus TEXT                    -- OPEN / CLOSED
);

CREATE TABLE IF NOT EXISTS IREMSystem (      -- FR8: every open/close decision
    logID          INTEGER PRIMARY KEY AUTOINCREMENT,
    dataID         INTEGER REFERENCES TrafficData(dataID),
    barrierID      INTEGER REFERENCES Barrier(barrierID),
    analysisResult TEXT,
    decision       TEXT,                  -- OPEN / CLOSE
    source         TEXT,                  -- AUTO (AI) or OFFICER
    confirmed      INTEGER,               -- 1 = Arduino confirmed
    timestamp      TEXT
);

CREATE TABLE IF NOT EXISTS TrafficOfficer (  -- FR9: login (hashed passwords)
    officerID INTEGER PRIMARY KEY AUTOINCREMENT,
    username  TEXT UNIQUE NOT NULL,
    password  TEXT NOT NULL,
    email     TEXT
);

CREATE TABLE IF NOT EXISTS Dashboard (       -- officer actions (login / open / close)
    viewID    INTEGER PRIMARY KEY AUTOINCREMENT,
    officerID INTEGER REFERENCES TrafficOfficer(officerID),
    control   TEXT,
    timestamp TEXT
);
