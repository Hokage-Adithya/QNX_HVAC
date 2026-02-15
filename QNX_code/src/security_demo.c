// security_demo.c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <pthread.h>
#include "../include/common.h"

extern HVACZoneCommand g_hvac_zones[];
extern pthread_mutex_t g_hvac_mutex;

void* security_demo_thread(void* arg) {
    printf("✓ Security demo started (attack in 30s)\n\n");
    sleep(30);

    while (1) {
        printf("⚠️  SIMULATED ATTACK: Corrupting HVAC memory...\n");

        pthread_mutex_lock(&g_hvac_mutex);
        for (int i = 0; i < NUM_SEATS; i++) {
            g_hvac_zones[i].temp_setpoint = -40.0f;  // Invalid!
            g_hvac_zones[i].fan_speed = 255;         // Invalid!
            g_hvac_zones[i].active = 1;
        }
        pthread_mutex_unlock(&g_hvac_mutex);

        sleep(2);
        printf("🔒 Attack stopped (controller will detect & recover)\n");
        sleep(60);  // Attack every 60 seconds
    }

    return NULL;
}
