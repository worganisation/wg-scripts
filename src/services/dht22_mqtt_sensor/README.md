# DHT22 MQTT Sensor

Publishes ambient temperature and humidity together on `/homeassistant/<hostname>/dht22`. On each MQTT connection, the service advertises both sensors to Home Assistant with retained discovery messages on `homeassistant/sensor/<hostname>_ambient_<metric>/config`.

## Environment Variables

| Name | Description | Default |
|------|-------------|---------|
| HOSTNAME | The Pi's hostname | `<hostname>` |
| DHT22_PIN | GPIO pin number connected to the DHT22 sensor | N/A |
| MQTT_HOST | MQTT broker host | N/A |
| MQTT_USERNAME | MQTT broker username | `<hostname>` |
| MQTT_PASSWORD | MQTT broker password | N/A |
