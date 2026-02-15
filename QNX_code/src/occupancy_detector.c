// occupancy_detector.c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pthread.h>
#include <unistd.h>
#include "../include/common.h"

// External shared data from radar_driver
extern RadarFrame g_current_frame;
extern pthread_mutex_t g_frame_mutex;
extern int g_frame_ready;

// Seat regions (x, y, radius in meters)
typedef struct {
    float x, y, radius;
} SeatRegion;

static const SeatRegion SEAT_REGIONS[NUM_SEATS] = {
    {0.5f, -0.4f, 0.5f},  // Seat 0: Driver
    {0.5f,  0.4f, 0.5f},  // Seat 1: Passenger
    {1.8f, -0.4f, 0.5f},  // Seat 2: Rear-left
    {1.8f,  0.4f, 0.5f}   // Seat 3: Rear-right
};

#define CLUSTER_EPSILON 0.15f
#define MIN_CLUSTER_POINTS 5
#define ADULT_MIN_POINTS 50
#define CHILD_MIN_POINTS 20
#define PET_MIN_POINTS 10

// Global occupancy state
SeatOccupancy g_current_occupancy[NUM_SEATS];
pthread_mutex_t g_occupancy_mutex = PTHREAD_MUTEX_INITIALIZER;

static float point_distance(RadarPoint* p1, RadarPoint* p2) {
    float dx = p1->x - p2->x;
    float dy = p1->y - p2->y;
    float dz = p1->z - p2->z;
    return sqrtf(dx*dx + dy*dy + dz*dz);
}

static int cluster_points(RadarPoint* points, int num_points) {
    int cluster_id = 0;

    for (int i = 0; i < num_points; i++) {
        points[i].cluster_id = -1;
    }

    for (int i = 0; i < num_points; i++) {
        if (points[i].cluster_id != -1) continue;

        int neighbors[MAX_POINTS];
        int neighbor_count = 0;

        for (int j = 0; j < num_points; j++) {
            if (point_distance(&points[i], &points[j]) < CLUSTER_EPSILON) {
                neighbors[neighbor_count++] = j;
            }
        }

        if (neighbor_count < MIN_CLUSTER_POINTS) {
            points[i].cluster_id = -2;
            continue;
        }

        points[i].cluster_id = cluster_id;

        for (int k = 0; k < neighbor_count; k++) {
            int ni = neighbors[k];
            if (points[ni].cluster_id == -2) points[ni].cluster_id = cluster_id;
            if (points[ni].cluster_id != -1) continue;
            points[ni].cluster_id = cluster_id;
        }

        cluster_id++;
    }

    return cluster_id;
}

static OccupantType classify_cluster(RadarPoint* points, int num_points, int cid,
                                     float* cx, float* cy, float* cz) {
    int count = 0;
    float sx = 0, sy = 0, sz = 0;

    for (int i = 0; i < num_points; i++) {
        if (points[i].cluster_id == cid) {
            count++;
            sx += points[i].x;
            sy += points[i].y;
            sz += points[i].z;
        }
    }

    if (count == 0) return EMPTY;

    *cx = sx / count;
    *cy = sy / count;
    *cz = sz / count;

    if (count >= ADULT_MIN_POINTS) return ADULT;
    if (count >= CHILD_MIN_POINTS) return CHILD;
    if (count >= PET_MIN_POINTS) return PET;
    return EMPTY;
}

static void assign_to_seats(RadarPoint* points, int num_points, int num_clusters) {
    for (int s = 0; s < NUM_SEATS; s++) {
        g_current_occupancy[s].seat_id = s;
        g_current_occupancy[s].type = EMPTY;
        g_current_occupancy[s].num_points = 0;
        g_current_occupancy[s].center_x = SEAT_REGIONS[s].x;
        g_current_occupancy[s].center_y = SEAT_REGIONS[s].y;
        g_current_occupancy[s].center_z = 0.5f;
    }

    for (int cid = 0; cid < num_clusters; cid++) {
        float cx, cy, cz;
        OccupantType type = classify_cluster(points, num_points, cid, &cx, &cy, &cz);

        if (type == EMPTY) continue;

        int nearest = -1;
        float mind = 999.9f;

        for (int s = 0; s < NUM_SEATS; s++) {
            float dx = cx - SEAT_REGIONS[s].x;
            float dy = cy - SEAT_REGIONS[s].y;
            float d = sqrtf(dx*dx + dy*dy);

            if (d < SEAT_REGIONS[s].radius && d < mind) {
                mind = d;
                nearest = s;
            }
        }

        if (nearest >= 0) {
            int pc = 0;
            for (int i = 0; i < num_points; i++) {
                if (points[i].cluster_id == cid) pc++;
            }

            g_current_occupancy[nearest].type = type;
            g_current_occupancy[nearest].num_points = pc;
            g_current_occupancy[nearest].center_x = cx;
            g_current_occupancy[nearest].center_y = cy;
            g_current_occupancy[nearest].center_z = cz;
        }
    }
}

static void print_occupancy() {
    static int ctr = 0;
    ctr++;
    if (ctr % 50 != 0) return;

    const char* names[] = {"EMPTY","PET","CHILD","ADULT"};
    printf("[OCCUPANCY] ");
    for (int i = 0; i < NUM_SEATS; i++) {
        printf("S%d:%s(%d) ", i, names[g_current_occupancy[i].type],
               g_current_occupancy[i].num_points);
    }
    printf("\n");
}

void* occupancy_detector_thread(void* arg) {
    printf("✓ Occupancy detector started\n");
    printf("  Algorithm: DBSCAN clustering\n\n");

    RadarFrame local;

    while (1) {
        pthread_mutex_lock(&g_frame_mutex);
        if (g_frame_ready) {
            memcpy(&local, &g_current_frame, sizeof(RadarFrame));
            g_frame_ready = 0;
            pthread_mutex_unlock(&g_frame_mutex);

            if (local.num_points > 0) {
                int clusters = cluster_points(local.points, local.num_points);
                pthread_mutex_lock(&g_occupancy_mutex);
                assign_to_seats(local.points, local.num_points, clusters);
                pthread_mutex_unlock(&g_occupancy_mutex);
                print_occupancy();
            }
        } else {
            pthread_mutex_unlock(&g_frame_mutex);
        }
        usleep(10000);
    }

    return NULL;
}

void get_current_occupancy(SeatOccupancy* occ) {
    pthread_mutex_lock(&g_occupancy_mutex);
    memcpy(occ, g_current_occupancy, sizeof(SeatOccupancy)*NUM_SEATS);
    pthread_mutex_unlock(&g_occupancy_mutex);
}