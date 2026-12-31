#pragma once

// Copy to config.local.h for a real deployment. CI builds with these defaults.
#ifndef RPM_WIFI_SSID
#define RPM_WIFI_SSID "rack-power"
#endif
#ifndef RPM_WIFI_PASS
#define RPM_WIFI_PASS "changeme"
#endif
#ifndef RPM_MQTT_HOST
#define RPM_MQTT_HOST "192.168.1.10"
#endif
#ifndef RPM_MQTT_PORT
#define RPM_MQTT_PORT 1883
#endif
#ifndef RPM_DEVICE_ID
#define RPM_DEVICE_ID "rack-power-1"
#endif

// Default scale factors assume a 9 VAC isolated adapter and 100 A : 50 mA CTs
// with the on-board 6.8 ohm burdens. Calibrate against a reference meter.
#ifndef RPM_VOLTS_PER_COUNT
#define RPM_VOLTS_PER_COUNT 0.0000142f
#endif
#ifndef RPM_AMPS_PER_COUNT
#define RPM_AMPS_PER_COUNT 0.0000125f
#endif
#ifndef RPM_WATTS_PER_COUNT
#define RPM_WATTS_PER_COUNT 0.00018f
#endif
#ifndef RPM_WH_PER_COUNT
#define RPM_WH_PER_COUNT 0.00012f
#endif
