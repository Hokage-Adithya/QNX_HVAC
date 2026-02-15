// gpio_control.c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdint.h>
#include <pthread.h>
#include <sys/neutrino.h>
#include <sys/mman.h>
#include <hw/inout.h>
#include <errno.h>
#include "../include/common.h"

extern void get_hvac_commands(HVACZoneCommand* cmds);

// GPIO pins for 4 LEDs (BCM numbering for Raspberry Pi)
#define GPIO_LED_ZONE0  17  // Physical pin 11
#define GPIO_LED_ZONE1  27  // Physical pin 13
#define GPIO_LED_ZONE2  22  // Physical pin 15
#define GPIO_LED_ZONE3  23  // Physical pin 16

#define GPIO_BASE 0xFE200000  // BCM2711 (Pi 4) GPIO base address
#define BLOCK_SIZE 4096

static volatile uint32_t* gpio_map = NULL;

// GPIO access macros
#define GPIO_SET(pin)   *(gpio_map + 7) = (1 << (pin))
#define GPIO_CLR(pin)   *(gpio_map + 10) = (1 << (pin))

static int gpio_init() {
    // Request I/O privileges
    if (ThreadCtl(_NTO_TCTL_IO, 0) == -1) {
        perror("ThreadCtl I/O privileges failed");
        return -1;
    }

    // Map GPIO memory
    uintptr_t gpio_ptr = mmap_device_io(BLOCK_SIZE, GPIO_BASE);
    if (gpio_ptr == (uintptr_t)MAP_FAILED) {
        perror("mmap_device_io failed");
        return -1;
    }

    gpio_map = (volatile uint32_t*)gpio_ptr;

    // Set pins as outputs
    uint32_t pins[] = {GPIO_LED_ZONE0, GPIO_LED_ZONE1, GPIO_LED_ZONE2, GPIO_LED_ZONE3};
    for (int i = 0; i < 4; i++) {
        uint32_t pin = pins[i];
        uint32_t reg = pin / 10;
        uint32_t shift = (pin % 10) * 3;

        // Clear function bits
        *(gpio_map + reg) &= ~(7 << shift);
        // Set as output (001)
        *(gpio_map + reg) |= (1 << shift);
    }

    printf("✓ GPIO initialized (LEDs on pins 17,27,22,23)\n");
    return 0;
}

static void set_led(uint32_t pin, int state) {
    if (gpio_map == NULL) return;

    if (state) {
        GPIO_SET(pin);
    } else {
        GPIO_CLR(pin);
    }
}

void* gpio_control_thread(void* arg) {
    printf("✓ GPIO controller started\n\n");

    if (gpio_init() != 0) {
        printf("⚠️  GPIO init failed - running without LEDs\n");
        return NULL;
    }

    uint32_t pins[] = {GPIO_LED_ZONE0, GPIO_LED_ZONE1, GPIO_LED_ZONE2, GPIO_LED_ZONE3};
    HVACZoneCommand cmds[NUM_SEATS];

    while (1) {
        get_hvac_commands(cmds);

        for (int i = 0; i < NUM_SEATS; i++) {
            // LED ON if zone is active and cooling
            int led_state = (cmds[i].active && cmds[i].fan_speed > 0);
            set_led(pins[i], led_state);
        }

        usleep(100000);  // Update at 10 Hz
    }

    return NULL;
}