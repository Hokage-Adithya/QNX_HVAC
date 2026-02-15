// radar_driver.c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <pthread.h>
#include <sched.h>
#include <unistd.h>
#include <errno.h>
#include "../include/common.h"

RadarFrame g_current_frame;
pthread_mutex_t g_frame_mutex = PTHREAD_MUTEX_INITIALIZER;
int g_frame_ready = 0;

int parse_radar_json(char* json, RadarFrame* frame) {
    char* ptr = strstr(json, "\"frame_id\":");
    if (ptr) sscanf(ptr, "\"frame_id\": %d", &frame->frame_id);

    ptr = strstr(json, "\"timestamp\":");
    if (ptr) sscanf(ptr, "\"timestamp\": %f", &frame->timestamp);

    ptr = strstr(json, "\"num_points\":");
    if (ptr) sscanf(ptr, "\"num_points\": %d", &frame->num_points);

    ptr = strstr(json, "\"scenario_name\": \"");
    if (ptr) {
        ptr += 18;
        char* end = strchr(ptr, '"');
        if (end) {
            int len = end - ptr;
            if (len > 63) len = 63;
            strncpy(frame->scenario_name, ptr, len);
            frame->scenario_name[len] = '\0';
        }
    }

    frame->num_points = 0;
    ptr = json;

    while ((ptr = strstr(ptr, "\"x\": ")) != NULL && frame->num_points < MAX_POINTS) {
        RadarPoint* p = &frame->points[frame->num_points];

        sscanf(ptr, "\"x\": %f", &p->x);
        ptr = strstr(ptr, "\"y\":");
        if (ptr) sscanf(ptr, "\"y\": %f", &p->y);
        ptr = strstr(ptr, "\"z\":");
        if (ptr) sscanf(ptr, "\"z\": %f", &p->z);
        ptr = strstr(ptr, "\"rcs\":");
        if (ptr) sscanf(ptr, "\"rcs\": %f", &p->rcs);
        ptr = strstr(ptr, "\"doppler\":");
        if (ptr) sscanf(ptr, "\"doppler\": %f", &p->doppler);

        p->cluster_id = -1;
        frame->num_points++;
        ptr += 4;
    }

    return frame->num_points;
}

void* radar_driver_thread(void* arg) {
    struct sched_param param;
    param.sched_priority = 200;

    if (pthread_setschedparam(pthread_self(), SCHED_FIFO, &param) != 0) {
        fprintf(stderr, "⚠️  Warning: Could not set priority\n");
    } else {
        printf("✓ Radar driver running at priority 200\n");
    }

    int sockfd = socket(AF_INET, SOCK_DGRAM, 0);
    if (sockfd < 0) {
        perror("❌ Socket creation failed");
        return NULL;
    }

    struct sockaddr_in servaddr;
    memset(&servaddr, 0, sizeof(servaddr));
    servaddr.sin_family = AF_INET;
    servaddr.sin_addr.s_addr = INADDR_ANY;
    servaddr.sin_port = htons(UDP_PORT_RADAR);

    if (bind(sockfd, (struct sockaddr*)&servaddr, sizeof(servaddr)) < 0) {
        perror("❌ Bind failed");
        close(sockfd);
        return NULL;
    }

    printf("✓ Radar driver listening on UDP port %d\n", UDP_PORT_RADAR);
    printf("  Waiting for data...\n\n");

    char* buffer = malloc(65536);
    if (!buffer) {
        fprintf(stderr, "❌ Memory allocation failed\n");
        close(sockfd);
        return NULL;
    }

    RadarFrame frame;

    while (1) {
        struct sockaddr_in clientaddr;
        socklen_t len = sizeof(clientaddr);

        int n = recvfrom(sockfd, buffer, 65535, 0, (struct sockaddr*)&clientaddr, &len);

        if (n < 0) {
            if (errno == EINTR) continue;
            perror("❌ Receive error");
            continue;
        }

        buffer[n] = '\0';

        if (parse_radar_json(buffer, &frame) >= 0) {
            pthread_mutex_lock(&g_frame_mutex);
            memcpy(&g_current_frame, &frame, sizeof(RadarFrame));
            g_frame_ready = 1;
            pthread_mutex_unlock(&g_frame_mutex);

            if (frame.frame_id % 50 == 0) {
                printf("[RADAR] Frame %3d | Scenario: %-20s | Points: %3d\n",
                       frame.frame_id, frame.scenario_name, frame.num_points);
            }
        }
    }

    free(buffer);
    close(sockfd);
    return NULL;
}

int main() {
    printf("═══════════════════════════════════════════════════════════\n");
    printf("  SafeCabin System (QNX 8.0)\n");
    printf("═══════════════════════════════════════════════════════════\n\n");

    pthread_t radar_tid;
    if (pthread_create(&radar_tid, NULL, radar_driver_thread, NULL) != 0) {
        perror("❌ Radar driver failed");
        return 1;
    }
    printf("✓ Radar driver started\n");

    extern void* occupancy_detector_thread(void*);
    pthread_t occ_tid;
    if (pthread_create(&occ_tid, NULL, occupancy_detector_thread, NULL) != 0) {
        perror("❌ Occupancy detector failed");
    }

    extern void* hvac_controller_thread(void*);
    pthread_t hvac_tid;
    if (pthread_create(&hvac_tid, NULL, hvac_controller_thread, NULL) != 0) {
        perror("❌ HVAC controller failed");
    }

    extern void* hvac_actuator_thread(void*);
    pthread_t act_tid;
    if (pthread_create(&act_tid, NULL, hvac_actuator_thread, NULL) != 0) {
        perror("❌ HVAC actuator failed");
    }

    extern void* security_demo_thread(void*);
    pthread_t sec_tid;
    if (pthread_create(&sec_tid, NULL, security_demo_thread, NULL) != 0) {
        perror("❌ Security demo failed");
    }

    extern void* gpio_control_thread(void*);
    pthread_t gpio_tid;
    if (pthread_create(&gpio_tid, NULL, gpio_control_thread, NULL) != 0) {
        printf("⚠️  GPIO controller failed (optional)\n");
    }

    printf("  Press Ctrl+C to exit\n\n");
    pthread_join(radar_tid, NULL);

    return 0;
}