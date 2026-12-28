"""Constants for the Star Projector Infrared integration."""

DOMAIN = "star_projector_ir"

CONF_EMITTER = "infrared_entity_id"
CONF_RECEIVER = "infrared_receiver_entity_id"
CONF_POWER = "power_entity_id"
CONF_AUTO_OFF = "auto_off_hours"
CONF_NEBULA_ON = "nebula_on"
CONF_LASER_ON = "laser_on"

# The BL-XK01 manual names an automatic shut-off after four hours.
DEFAULT_AUTO_OFF = 4
