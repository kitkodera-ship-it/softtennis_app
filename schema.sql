PRAGMA foreign_keys = ON;

CREATE TABLE Members (
    member_id  VARCHAR PRIMARY KEY,
    name       VARCHAR NOT NULL,
    join_year  INTEGER NOT NULL,
    role       VARCHAR NOT NULL
);

CREATE TABLE Courts (
    court_id    VARCHAR PRIMARY KEY,
    court_name  VARCHAR NOT NULL,
    surface     VARCHAR NOT NULL,
    cancel_days INTEGER NOT NULL
);

CREATE TABLE DayChiefs (
    day_of_week       VARCHAR PRIMARY KEY,
    head_chief_id      VARCHAR NOT NULL,
    assistant_chief_id VARCHAR NOT NULL,
    FOREIGN KEY (head_chief_id)      REFERENCES Members (member_id),
    FOREIGN KEY (assistant_chief_id) REFERENCES Members (member_id),
    CHECK (head_chief_id <> assistant_chief_id)
);

CREATE TABLE Practices (
    practice_id     VARCHAR PRIMARY KEY,
    practice_date   DATE NOT NULL,
    start_time      VARCHAR NOT NULL,
    end_time        VARCHAR NOT NULL,
    court_id        VARCHAR NOT NULL,
    status          VARCHAR,
    status_fixed_on DATE,
    FOREIGN KEY (court_id) REFERENCES Courts (court_id)
);

CREATE TABLE Attendance (
    practice_id VARCHAR,
    member_id   VARCHAR,
    status      VARCHAR NOT NULL,
    PRIMARY KEY (practice_id, member_id),
    FOREIGN KEY (practice_id) REFERENCES Practices (practice_id),
    FOREIGN KEY (member_id)   REFERENCES Members (member_id)
);

CREATE VIEW View_PracticeLiveCount AS
SELECT
    P.practice_id,
    P.practice_date,
    C.court_name,
    C.cancel_days,
    date(P.practice_date, '-' || C.cancel_days || ' days') AS cancel_deadline,
    COUNT(CASE WHEN A.status IN ('参加', '遅刻') THEN 1 END) AS live_participant_count,
    P.status AS fixed_status,
    P.status_fixed_on
FROM Practices P
JOIN Courts C ON P.court_id = C.court_id
LEFT JOIN Attendance A ON P.practice_id = A.practice_id
GROUP BY P.practice_id;
