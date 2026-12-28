# BC7215 as an infrared emitter and receiver

This patch is for people who already use
[bc7215_ac_esphome](https://github.com/timj-code/bc7215_ac_esphome) (MIT) to
control an air conditioner. It lets the same device also send and receive NEC
remote keys. Air conditioner control and pairing stay as they are.

1. In your checkout of version 1.7.2, run `git apply infrared.patch`.
2. Add this to your ESPHome configuration and install it:

   ```yaml
   infrared:
     - platform: bc7215_ac
       type: emitter
       name: "IR Emitter"
     - platform: bc7215_ac
       type: receiver
       name: "IR Receiver"
   ```

The BC7215 works with decoded frames instead of raw timings, so only NEC
commands get through. That covers this projector, but not every remote.
