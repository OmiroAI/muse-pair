"""Small desktop setup window. All USB and BLE operations run outside Tk's thread."""
import asyncio
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk

from .bridge import run


def show(args):
    window = tk.Tk()
    window.title("Muse Pair")
    panel = ttk.Frame(window, padding=20)
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="Pair your phone with Muse", font=("TkDefaultFont", 16, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Connect your Android phone by USB. Approve USB debugging, then start pairing in the app you want to connect to Muse.",
              wraplength=408, justify="left").pack(anchor="w", pady=(10, 14))
    status = tk.StringVar(value="Ready to connect.")
    ttk.Label(panel, textvariable=status, wraplength=408, justify="left").pack(anchor="w", pady=(0, 16))
    events = queue.Queue()
    worker = None
    cancel = threading.Event()
    closing = False

    def work():
        async def perform():
            relay = asyncio.create_task(run(args, sys.platform, lambda s: events.put(("status", s))))
            try:
                while not relay.done():
                    if cancel.is_set():
                        relay.cancel()
                        break
                    await asyncio.sleep(.1)
                if await relay:
                    events.put(("status", "Paired. You can unplug the phone."))
            finally:
                if not relay.done():
                    relay.cancel()
                await asyncio.gather(relay, return_exceptions=True)
        try:
            asyncio.run(perform())
        except asyncio.CancelledError:
            events.put(("status", "Stopped."))
        except RuntimeError as error:
            events.put(("status", str(error)))
        except Exception:
            events.put(("status", "Connection failed. Check USB debugging, Bluetooth permissions and the setup guide."))
        finally:
            events.put(("done", None))

    def toggle():
        nonlocal worker
        if worker and worker.is_alive():
            cancel.set()
            button.config(state="disabled")
            return
        cancel.clear()
        status.set("Connecting to the phone…")
        button.config(text="Stop")
        worker = threading.Thread(target=work)
        worker.start()

    def close():
        nonlocal closing
        if worker and worker.is_alive():
            closing = True
            cancel.set()
            status.set("Closing the connection…")
        else:
            window.destroy()

    def refresh():
        while not events.empty():
            kind, value = events.get_nowait()
            if kind == "status":
                status.set(value)
            else:
                if closing:
                    window.destroy()
                    return
                button.config(text="Connect phone", state="normal")
        window.after(120, refresh)

    button = ttk.Button(panel, text="Connect phone", command=toggle)
    button.pack(anchor="w")
    window.protocol("WM_DELETE_WINDOW", close)
    window.after(120, refresh)
    window.mainloop()
