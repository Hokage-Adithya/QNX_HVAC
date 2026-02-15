// hvac_actuator.c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <pthread.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include "../include/common.h"

extern void get_hvac_commands(HVACZoneCommand* cmds);

#define HVAC_BROADCAST_PORT 5005

void* hvac_actuator_thread(void* arg) {
    printf("✓ HVAC actuator started\n\n");

    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    if (sock < 0) {
        perror("❌ Socket creation failed");
        return NULL;
    }

    int on = 1;
    setsockopt(sock, SOL_SOCKET, SO_BROADCAST, &on, sizeof(on));

    struct sockaddr_in bcast;
    memset(&bcast, 0, sizeof(bcast));
    bcast.sin_family = AF_INET;
    bcast.sin_port = htons(HVAC_BROADCAST_PORT);
    bcast.sin_addr.s_addr = inet_addr("255.255.255.255");

    HVACZoneCommand cmds[NUM_SEATS];

    while (1) {
        get_hvac_commands(cmds);

        float power = 0.0f;
        char payload[1024];
        int off = 0;

        off += snprintf(payload+off, sizeof(payload)-off,
                       "{\"timestamp\": %.3f,\"zones\":[", (double)time(NULL));

        for (int i = 0; i < NUM_SEATS; i++) {
            if (cmds[i].active) power += 200.0f + (cmds[i].fan_speed * 3.0f);
            off += snprintf(payload+off, sizeof(payload)-off,
                           "{\"zone\":%d,\"temp\": %.1f,\"fan\":%d,\"active\":%d}%s",
                           i, cmds[i].temp_setpoint, cmds[i].fan_speed, cmds[i].active,
                           (i==NUM_SEATS-1) ? "" : ",");
        }

        off += snprintf(payload+off, sizeof(payload)-off, "],\"power\": %.1f}", power);

        sendto(sock, payload, strlen(payload), 0, (struct sockaddr*)&bcast, sizeof(bcast));
        usleep(200000); // 200ms = 5 Hz
    }

    close(sock);
    return NULL;
}