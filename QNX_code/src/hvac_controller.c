// hvac_controller.c - AIR-GAP SECURED VERSION
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <unistd.h>
#include <time.h>
#include "../include/common.h"

extern void get_current_occupancy(SeatOccupancy* occ);

// ============= SECURITY CONFIGURATION =============
#define AIR_GAP_MODE 1              // 1 = Local only, 0 = Allow network
#define ENABLE_WATCHDOG 1           // Watchdog timer protection
#define ENABLE_RATE_LIMIT 1         // Rate limiting
#define ENABLE_BOUNDS_CHECK 1       // Strict input validation

// ============= HVAC PARAMETERS =============
#define TEMP_MIN 16.0f
#define TEMP_MAX 30.0f
#define TEMP_COMFORTABLE 22.0f
#define TEMP_ECO 28.0f
#define TEMP_EMERGENCY 18.0f

#define FAN_MIN 0
#define FAN_MAX 100
#define FAN_OFF 0
#define FAN_LOW 30
#define FAN_MEDIUM 60
#define FAN_HIGH 100

// ============= SECURITY LIMITS =============
#define MAX_COMMANDS_PER_SECOND 50
#define WATCHDOG_TIMEOUT_SEC 5
#define MAX_CONSECUTIVE_ERRORS 10

// ============= GLOBAL STATE =============
HVACZoneCommand g_hvac_zones[NUM_SEATS];
pthread_mutex_t g_hvac_mutex = PTHREAD_MUTEX_INITIALIZER;

// Security state
static time_t last_update_time = 0;
static int consecutive_errors = 0;
static int security_violations = 0;
static int is_safe_mode = 0;

// ============= SECURITY FUNCTIONS =============

/**
 * Input validation - bounds checking
 */
static int validate_hvac_command(HVACZoneCommand* cmd, int zone_id) {
    // Zone ID check
    if (zone_id < 0 || zone_id >= NUM_SEATS) {
        fprintf(stderr, "🚨 SECURITY: Invalid zone %d\n", zone_id);
        security_violations++;
        return 0;
    }
    
    // Temperature bounds check
    if (cmd->temp_setpoint < TEMP_MIN || cmd->temp_setpoint > TEMP_MAX) {
        fprintf(stderr, "🚨 SECURITY: Invalid temp %.1f°C (zone %d)\n", 
                cmd->temp_setpoint, zone_id);
        security_violations++;
        return 0;
    }
    
    // Fan speed bounds check
    if (cmd->fan_speed < FAN_MIN || cmd->fan_speed > FAN_MAX) {
        fprintf(stderr, "🚨 SECURITY: Invalid fan %d%% (zone %d)\n", 
                cmd->fan_speed, zone_id);
        security_violations++;
        return 0;
    }
    
    // Active flag check
    if (cmd->active != 0 && cmd->active != 1) {
        fprintf(stderr, "🚨 SECURITY: Invalid active flag %d (zone %d)\n", 
                cmd->active, zone_id);
        security_violations++;
        return 0;
    }
    
    return 1; // VALID
}

/**
 * Rate limiting - prevent DoS attacks
 */
static int check_rate_limit() {
#if ENABLE_RATE_LIMIT
    static int command_count = 0;
    static time_t last_second = 0;
    
    time_t now = time(NULL);
    
    if (now != last_second) {
        // Reset counter every second
        command_count = 0;
        last_second = now;
    }
    
    command_count++;
    
    if (command_count > MAX_COMMANDS_PER_SECOND) {
        fprintf(stderr, "🚨 RATE LIMIT: Too many commands (%d/sec)\n", command_count);
        security_violations++;
        return 0; // BLOCK
    }
#endif
    
    return 1; // ALLOW
}

/**
 * Watchdog timer - detect frozen/stuck processes
 */
static void watchdog_check() {
#if ENABLE_WATCHDOG
    time_t now = time(NULL);
    
    if (last_update_time == 0) {
        last_update_time = now;
        return;
    }
    
    time_t elapsed = now - last_update_time;
    
    if (elapsed > WATCHDOG_TIMEOUT_SEC) {
        fprintf(stderr, "🚨 WATCHDOG: Controller frozen for %ld sec! Resetting...\n", 
                elapsed);
        reset_to_safe_mode();
        last_update_time = now;
    }
#endif
}

/**
 * Safe mode - fallback to guaranteed safe state
 */
void reset_to_safe_mode() {
    fprintf(stderr, "🔒 ENTERING SAFE MODE\n");
    
    is_safe_mode = 1;
    
    // Safe default: moderate cooling on all zones
    for (int i = 0; i < NUM_SEATS; i++) {
        g_hvac_zones[i].temp_setpoint = 24.0f;  // Comfortable default
        g_hvac_zones[i].fan_speed = 40;         // Moderate fan
        g_hvac_zones[i].active = 1;             // All zones active
    }
    
    fprintf(stderr, "✅ HVAC reset to SAFE MODE (24°C @ 40%% all zones)\n");
    
    // Reset error counters
    consecutive_errors = 0;
}

/**
 * Anomaly detection - detect unusual patterns
 */
static int detect_anomaly(HVACZoneCommand* cmds) {
    int all_max = 1;
    int all_min = 1;
    
    for (int i = 0; i < NUM_SEATS; i++) {
        if (cmds[i].temp_setpoint != TEMP_MIN || cmds[i].fan_speed != FAN_MAX) {
            all_max = 0;
        }
        if (cmds[i].temp_setpoint != TEMP_MAX || cmds[i].fan_speed != FAN_MIN) {
            all_min = 0;
        }
    }
    
    // Suspicious: all zones at extreme values
    if (all_max && !is_safe_mode) {
        fprintf(stderr, "⚠️ ANOMALY: All zones at MIN temp/MAX fan (attack?)\n");
        return 1;
    }
    
    if (all_min && !is_safe_mode) {
        fprintf(stderr, "⚠️ ANOMALY: All zones at MAX temp/MIN fan (attack?)\n");
        return 1;
    }
    
    return 0; // Normal
}

/**
 * Security logger
 */
static void log_security_event(const char* event) {
    FILE* log = fopen("/tmp/safecabin_security.log", "a");
    if (log) {
        time_t now = time(NULL);
        char* timestr = ctime(&now);
        timestr[strlen(timestr)-1] = '\0'; // Remove newline
        
        fprintf(log, "[%s] %s\n", timestr, event);
        fclose(log);
    }
}

/**
 * Main HVAC calculation logic (with security)
 */
static void calculate_hvac(SeatOccupancy* occ) {
    // Update watchdog timestamp
    last_update_time = time(NULL);
    
    // Check rate limit
    if (!check_rate_limit()) {
        consecutive_errors++;
        if (consecutive_errors > MAX_CONSECUTIVE_ERRORS) {
            fprintf(stderr, "🚨 TOO MANY ERRORS - ENTERING SAFE MODE\n");
            reset_to_safe_mode();
            log_security_event("SAFE MODE: Too many consecutive errors");
        }
        return;
    }
    
    // Reset error counter on success
    consecutive_errors = 0;
    
    // Count occupants
    int total = 0;
    int child_alone = 0;
    
    for (int i = 0; i < NUM_SEATS; i++) {
        if (occ[i].type != EMPTY) total++;
    }
    
    // Detect child alone emergency
    if (total == 1) {
        for (int i = 0; i < NUM_SEATS; i++) {
            if (occ[i].type == CHILD) {
                child_alone = 1;
                break;
            }
        }
    }
    
    // EMERGENCY MODE: Child left alone
    if (child_alone) {
        fprintf(stderr, "🚨🚨🚨 EMERGENCY: CHILD ALONE DETECTED! 🚨🚨🚨\n");
        fprintf(stderr, "🚨 ACTIVATING MAXIMUM COOLING ON ALL ZONES\n");
        
        for (int i = 0; i < NUM_SEATS; i++) {
            g_hvac_zones[i].temp_setpoint = TEMP_EMERGENCY;
            g_hvac_zones[i].fan_speed = FAN_HIGH;
            g_hvac_zones[i].active = 1;
        }
        
        log_security_event("EMERGENCY: Child alone - max cooling activated");
        is_safe_mode = 0; // Not in safe mode, this is intentional emergency
        return;
    }
    
    // Exit safe mode if we're back to normal
    if (is_safe_mode && total > 0) {
        fprintf(stderr, "✅ Exiting SAFE MODE - resuming normal operation\n");
        is_safe_mode = 0;
    }
    
    // NORMAL MODE: Zone-based control
    for (int s = 0; s < NUM_SEATS; s++) {
        if (occ[s].type == EMPTY) {
            // Empty seat: ECO mode (minimal cooling)
            g_hvac_zones[s].temp_setpoint = TEMP_ECO;
            g_hvac_zones[s].fan_speed = FAN_OFF;
            g_hvac_zones[s].active = 0;
        } 
        else if (occ[s].type == ADULT) {
            // Adult: comfortable cooling
            g_hvac_zones[s].temp_setpoint = TEMP_COMFORTABLE;
            g_hvac_zones[s].fan_speed = FAN_MEDIUM;
            g_hvac_zones[s].active = 1;
        } 
        else if (occ[s].type == CHILD) {
            // Child: slightly cooler (children need more cooling)
            g_hvac_zones[s].temp_setpoint = TEMP_COMFORTABLE - 1.0f;
            g_hvac_zones[s].fan_speed = FAN_MEDIUM;
            g_hvac_zones[s].active = 1;
        } 
        else { // PET
            // Pet: comfortable cooling
            g_hvac_zones[s].temp_setpoint = TEMP_COMFORTABLE;
            g_hvac_zones[s].fan_speed = FAN_LOW;
            g_hvac_zones[s].active = 1;
        }
        
        // Validate each command
#if ENABLE_BOUNDS_CHECK
        if (!validate_hvac_command(&g_hvac_zones[s], s)) {
            fprintf(stderr, "❌ VALIDATION FAILED for zone %d - using safe defaults\n", s);
            g_hvac_zones[s].temp_setpoint = 24.0f;
            g_hvac_zones[s].fan_speed = 40;
            g_hvac_zones[s].active = 1;
            log_security_event("VALIDATION FAILED - safe defaults applied");
        }
#endif
    }
    
    // Anomaly detection
    if (detect_anomaly(g_hvac_zones)) {
        log_security_event("ANOMALY DETECTED - potential attack");
    }
}

/**
 * Status printer
 */
static void print_hvac() {
    static int pc = 0;
    pc++;
    if (pc % 50 != 0) return;
    
    printf("[HVAC%s] ", is_safe_mode ? "-SAFE" : "");
    float power = 0;
    
    for (int i = 0; i < NUM_SEATS; i++) {
        if (g_hvac_zones[i].active) {
            printf("Z%d: %.0f°C@%d%% ", i, 
                   g_hvac_zones[i].temp_setpoint,
                   g_hvac_zones[i].fan_speed);
            power += 200.0f + (g_hvac_zones[i].fan_speed * 3.0f);
        } else {
            printf("Z%d:OFF ", i);
        }
    }
    
    float savings = ((2200.0f - power) / 2200.0f) * 100.0f;
    printf("| Power: %.0fW | Savings: %.1f%% ", power, savings);
    
    if (security_violations > 0) {
        printf("| 🔒 Violations: %d", security_violations);
    }
    
    printf("\n");
}

/**
 * Main HVAC controller thread
 */
void* hvac_controller_thread(void* arg) {
    printf("✅ HVAC controller started\n");
    printf("  Strategy: Zone-based (4 zones)\n");
    
#if AIR_GAP_MODE
    printf("  🔒 AIR-GAP MODE: Enabled (local control only)\n");
#else
    printf("  ⚠️  AIR-GAP MODE: Disabled (network control allowed)\n");
#endif

#if ENABLE_WATCHDOG
    printf("  🔒 Watchdog: Enabled (%d sec timeout)\n", WATCHDOG_TIMEOUT_SEC);
#endif

#if ENABLE_RATE_LIMIT
    printf("  🔒 Rate Limit: Enabled (%d cmd/sec max)\n", MAX_COMMANDS_PER_SECOND);
#endif

#if ENABLE_BOUNDS_CHECK
    printf("  🔒 Input Validation: Enabled\n");
#endif
    
    printf("\n");
    
    SeatOccupancy occ[NUM_SEATS];
    
    // Initialize to safe state
    reset_to_safe_mode();
    is_safe_mode = 0; // Start in normal mode
    
    while (1) {
        // Check watchdog
        watchdog_check();
        
        // Get current occupancy
        get_current_occupancy(occ);
        
        // Calculate HVAC settings with security
        pthread_mutex_lock(&g_hvac_mutex);
        calculate_hvac(occ);
        pthread_mutex_unlock(&g_hvac_mutex);
        
        // Print status
        print_hvac();
        
        usleep(100000); // 100ms = 10 Hz
    }
    
    return NULL;
}

/**
 * Thread-safe getter for HVAC commands
 */
void get_hvac_commands(HVACZoneCommand* cmds) {
    pthread_mutex_lock(&g_hvac_mutex);
    memcpy(cmds, g_hvac_zones, sizeof(HVACZoneCommand) * NUM_SEATS);
    pthread_mutex_unlock(&g_hvac_mutex);
}