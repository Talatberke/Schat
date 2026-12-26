"""El sıkışma hata ayıklama: her zarfın akışını izler."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from secretchat import messages
from secretchat.room import Client, Host


def trace(name, side, seen):
    """handle_envelope devreden çıkmadan ham izleme: orijinal callback sarılır."""
    original = side.channel.on_message

    def wire(topic, payload):
        envelope_type = "invalid"
        try:
            env = messages.decode_envelope(payload)
            envelope_type = env.get("t", "unknown")
            print(f"[{name}] envelope={env.get('t')} announce={bool(env.get('announce'))}")
        except Exception:
            print(f"[{name}] invalid envelope")
        if original:
            original(topic, payload)
        seen[name].append(envelope_type)

    side.channel.on_message = wire


seen = {"host": [], "client": []}

h = Host("kurucu")
print("host start:", h.start())
trace("host", h, seen)

c = Client("katilan", h.room_code)
print("client start:", c.start())
trace("client", c, seen)

print("joined:", c.wait_joined(25))
print("host member count:", len(h.members))
print("SAS values match:", c.sas == next(iter(h.pending_sas.values()), ""))

c.send_chat("ping")
time.sleep(2)

client_msgs, host_msgs = [], []
c.on_message = lambda s, t, sys_: client_msgs.append((s, t))
h.on_message = lambda s, t, sys_: host_msgs.append((s, t))
h.send_chat("pong")
c.send_chat("ping2")
time.sleep(3)
print("client messages received:", len(client_msgs))
print("host messages received:", len(host_msgs))

c.leave()
h.stop()
print("done")
