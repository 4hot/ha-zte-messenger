"""ZTE SMS Messenger constants."""

DOMAIN = "zte_sms_messenger"
ZTE_DOMAIN = "zte_ng_router"
CONF_ZTE_ENTRY_ID = "zte_entry_id"
CONF_SENSOR_ENTITY = "sensor_entity"
CONF_TEXT_ENTITY = "text_entity"
CONF_BUTTON_ENTITY = "button_entity"
PANEL_URL = "zte-sms-messenger"
PANEL_WEB_COMPONENT = "zte-sms-messenger-panel"
PANEL_ASSET = "/zte_sms_messenger_static/zte-sms-messenger.js"
UPDATED_EVENT = "zte_sms_messenger_updated"
NEW_SMS_EVENT = "zte_sms_messenger_new_sms"
SMS_COMPOSE_DEFAULT = "number,message"
MAX_COMPOSE_LENGTH = 255  # Limit set by ZTE NG Router's text entity.
MAX_ARCHIVE_MESSAGES = 10000

ENTITY_UNIQUE_SUFFIXES = {
    CONF_SENSOR_ENTITY: ("sensor", "_sms_latest"),
    CONF_TEXT_ENTITY: ("text", "_sms_compose_text"),
    CONF_BUTTON_ENTITY: ("button", "_send_sms"),
}
