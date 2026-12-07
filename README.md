# ZTE SMS Messenger for Home Assistant

Read and send SMS from the Home Assistant sidebar using a ZTE router. The messenger groups messages by number, archives them in Home Assistant and notifies you when a new incoming message is imported.

![ZTE SMS Messenger sidebar in Home Assistant](docs/images/zte-sms-messenger.webp)

## Required integration

Install and configure [ZTE NG Router by rosenrot00](https://github.com/rosenrot00/ha-zte-ng-router) first. Use a router and firmware that expose SMS through that integration. Check that SMS works there before adding the messenger.

Enable these three entities on the **same ZTE NG Router device**. Use **Settings → Devices & services → Entities** to enable them if necessary.

| Entity in Home Assistant | Entity domain | ZTE NG Router identifier ends in |
|---|---|---|
| Latest SMS | `sensor` | `_sms_latest` |
| SMS compose | `text` | `_sms_compose_text` |
| Send SMS | `button` | `_send_sms` |

You need a Home Assistant administrator account to open and use the panel. The messenger uses the existing ZTE NG Router connection, so enter your router credentials when configuring that integration.

## Install with HACS

1. In HACS, open **⋮ → Custom repositories**.
2. Enter `https://github.com/4hot/ha-zte-messenger` and choose **Integration**.
3. Download **ZTE SMS Messenger**, then restart Home Assistant.

[Open ZTE SMS Messenger in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=4hot&repository=ha-zte-messenger&category=integration)

## Install manually

1. Download [integration.zip](https://github.com/4hot/ha-zte-messenger/releases/latest/download/integration.zip).
2. Open the ZIP. Copy the `zte_sms_messenger` folder from its `custom_components` directory into `/config/custom_components/`. The final path is `/config/custom_components/zte_sms_messenger/manifest.json`.
3. Restart Home Assistant.

## Set up the messenger

1. Open **Settings → Devices & services → Add integration → ZTE SMS Messenger**.
2. Choose the ZTE router if Home Assistant asks, then select **Latest SMS**, **SMS compose** and **Send SMS**.
3. Open **SMS Messenger** in the sidebar. Use **Configure** on the integration entry to change the entity selection later.

The messenger imports the SMS snapshot supplied by ZTE NG Router. New messages arrive on the upstream integration's polling schedule. Each configured router has its own local archive. Deleting a message in the panel removes it from the Home Assistant archive only. Outgoing status reflects the router's sent items. Check those items before retrying an uncertain send.

## Notifications and storage

New inbound messages trigger a Home Assistant persistent notification and the `zte_sms_messenger_new_sms` event. Use that event to trigger a Home Assistant automation if you also want a push notification. The event carries identifiers for the integration entry and message. Use the sidebar to read the message.

A local archive of up to 10,000 messages per entry stores message text and phone numbers in plaintext in Home Assistant's `.storage` directory. Home Assistant backups can contain that archive. The ZTE compose entity also holds the outgoing text during sending. To keep future compose states out of Recorder, add your actual compose entity ID to the existing Recorder configuration:

```yaml
recorder:
  exclude:
    entities:
      - text.your_router_sms_compose_text
```

Use the messenger or your own sending automation for a given router at any one time. They share the same compose entity. Firmware and upstream integration changes can affect synchronization.

## Icon credits

The seven bundled icons are from [Streamline Freehand Color](https://icon-sets.iconify.design/streamline-freehand-color/) by [Streamline](https://github.com/webalys-hq/streamline-vectors), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The paths are adapted to use the current Home Assistant theme color. Icons used are `email-action-sync-1`, `email-action-warning`, `email-action-delete-junk-1`, `send-email-paper-plane-1`, `send-email-fly`, `email-action-download` and `envelope-paper-document`.
