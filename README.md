# Roku Smart Home for Home Assistant

Custom integration for Roku Smart Home plugs and bulbs, built on the unofficial
[`roku-smarthome`](https://github.com/addition-official/roku-smarthome) library. Not affiliated with Roku.

- Bulbs become `light` entities (brightness, color temperature, RGB on color bulbs)
- Plugs become `switch` entities
- Roku room groups are not exposed (use Home Assistant groups); their devices appear individually
- Cloud push: state changes made in the Roku app, voice assistants, or on the device show up live; a 60 s poll is the fallback

## Install
<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Saintroi&repository=ha-roku-smarthome&category=integration)

Add this repository to the Home Assistant Marketplace (or HACS) as a custom repository, category **Integration**, and install **Roku Smart Home**.

Manual install: copy `custom_components/roku_smarthome` into your `config/custom_components/` folder.
<!-- ha-marketplace:exclude-end -->

Restart Home Assistant if prompted, then go to **Settings > Devices & services > Add integration > Roku Smart Home**.

## Sign in

Roku has no public API and emails a code on every login, so the integration uses your browser session cookie:

1. Sign in at https://my.roku.com/smarthome on a desktop browser.
2. DevTools (F12) > **Network**, filter for `leaves`, reload the page.
3. Click the `leaves` request and copy the whole `Cookie` request header value.
4. Paste it into the integration's setup form.

The cookie is stored in `config/.storage/roku_smarthome_cookies.json`. Roku renews it on each request and the library saves the renewal, so it stays valid as long as the integration runs. If it ever expires, Home Assistant prompts you to re-authenticate.

## Notes

- RGB support is inferred from the bulb's reported state (Roku doesn't advertise it), so a color bulb that has only ever been in white mode may show color temperature only until it reports RGB.
- Cameras are ignored.
- Unofficial and cloud-only: Roku can change or remove the endpoints at any time.
- The cookie is a working login to your Roku account; keep `roku_smarthome_cookies.json` private and never paste it into bug reports.

## Credits

All communication with Roku is done by [`roku-smarthome`](https://github.com/addition-official/roku-smarthome) by addition-official (MIT).
