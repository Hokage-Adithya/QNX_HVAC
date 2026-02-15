// common.h
#ifndef COMMON_H
#define COMMON_H

#include <stdint.h>

// ============= CONFIGURATION =============
#define NUM_SEATS 4
#define MAX_POINTS 200

// Network ports
#define UDP_PORT_RADAR 5002
#define UDP_PORT_HVAC_OUT 5005

// ============= DATA STRUCTURES =============

// Radar point structure
typedef struct {
    float x;           // Forward position (meters)
    float y;           // Lateral position (meters)
    float z;           // Height (meters)
    float rcs;         // Radar cross-section
    float doppler;     // Doppler velocity (m/s)
    int cluster_id;    // Cluster assignment (-1 = unassigned)
} RadarPoint;

// Radar frame structure
typedef struct {
    int frame_id;
    float timestamp;
    int num_points;
    RadarPoint points[MAX_POINTS];
    char scenario_name[64];
} RadarFrame;

// Occupant types
typedef enum {
    EMPTY = 0,
    PET = 1,
    CHILD = 2,
    ADULT = 3
} OccupantType;

// Seat occupancy structure
typedef struct {
    int seat_id;
    OccupantType type;
    int num_points;
    float center_x;
    float center_y;
    float center_z;
} SeatOccupancy;

// HVAC zone command
typedef struct {
    float temp_setpoint;  // Celsius
    int fan_speed;        // 0-100%
    int active;           // 0=off, 1=on
} HVACZoneCommand;

#endif // COMMON_H