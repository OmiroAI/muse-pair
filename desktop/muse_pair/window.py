"""Small desktop setup window. All USB and BLE operations run outside Tk's thread."""
import asyncio
import queue
import sys
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .bridge import run


def show(args):
    window = tk.Tk()
    window.title("Muse Pair")
    panel = ttk.Frame(window, padding=20)
    panel.pack(fill="both", expand=True)
    ttk.Label(panel, text="Pair your phone with Muse", font=("TkDefaultFont", 16, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Meta’s Gadget SDK uses Bluetooth so you can approve a nearby gadget in Muse. This computer acts as the gadget once. After setup, your phone sends notes over the internet.",
              wraplength=408, justify="left").pack(anchor="w", pady=(10, 14))
    desktop = tk.BooleanVar(value=True)
    credentials = ttk.Frame(panel)
    sdk = ttk.Entry(credentials, show="•", width=46)
    mode = ttk.Checkbutton(panel, text="Pair on this computer without USB", variable=desktop)
    mode.pack(anchor="w")
    credentials.pack(anchor="w")
    ttk.Label(credentials, text="Personal Gadget SDK token for desktop pairing").pack(anchor="w")
    ttk.Button(credentials, text="Open Muse token portal", command=lambda: webbrowser.open(
        "https://gadgets.muse.ai/settings/sdk-tokens")).pack(anchor="w")
    sdk.pack(anchor="w", pady=(0, 8))
    steps = ttk.Label(panel, wraplength=408, justify="left")
    steps.pack(anchor="w")
    def update_method():
        if desktop.get():
            credentials.pack(before=steps, anchor="w")
            steps.config(text="1. Create a personal Gadget SDK token in the portal and paste it above.\n2. Choose Start pairing. In Muse on your signed-in device, open Settings → Devices → Add a device and approve the matching name.")
        else:
            credentials.pack_forget()
            steps.config(text="1. Connect your phone with a USB data cable and allow USB debugging.\n2. Start USB pairing in Open Pocket, then choose Start pairing here.")
    mode.config(command=update_method)
    update_method()
    result = None
    gadget = tk.StringVar()
    ttk.Label(panel, textvariable=gadget).pack(anchor="w")
    status = tk.StringVar(value="Ready to connect.")
    ttk.Label(panel, textvariable=status, wraplength=408, justify="left").pack(anchor="w", pady=(0, 16))
    events = queue.Queue()
    worker = None
    cancel = threading.Event()
    closing = False

    def work(on_desktop, maker_token):
        async def perform():
            from .portable import pair
            def report(s):
                events.put(("status", s))
            def show_name(name):
                events.put(("gadget", name))
            action = pair(maker_token, sys.platform, args.hci_index, report, show_name) if on_desktop else run(args, sys.platform, report)
            relay = asyncio.create_task(action)
            try:
                while not relay.done():
                    if cancel.is_set():
                        relay.cancel()
                        break
                    await asyncio.sleep(.1)
                value = await relay
                if on_desktop and value:
                    events.put(("token", value))
                elif value:
                    events.put(("status", "Paired. You can unplug the phone."))
            finally:
                if not relay.done():
                    relay.cancel()
                await asyncio.gather(relay, return_exceptions=True)
        try:
            asyncio.run(perform())
        except asyncio.CancelledError:
            events.put(("status", "Stopped."))
        except TimeoutError:
            events.put(("status", "Pairing timed out. Start again and approve the gadget in Muse."))
        except RuntimeError as error:
            events.put(("status", str(error)))
        except Exception:
            events.put(("status", "Connection failed. Check Bluetooth permissions and the setup guide."))
        finally:
            events.put(("done", None))

    def toggle():
        nonlocal worker
        if worker and worker.is_alive():
            cancel.set()
            button.config(state="disabled")
            return
        cancel.clear()
        status.set("Starting pairing…")
        button.config(text="Stop")
        worker = threading.Thread(target=work, args=(desktop.get(), sdk.get()))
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
        nonlocal result
        while not events.empty():
            kind, value = events.get_nowait()
            if kind == "gadget":
                gadget.set("Choose in Muse: " + value)
            elif kind == "status":
                status.set(value)
            elif kind == "token":
                result = value
                sdk.delete(0, "end")
                status.set("Approved. Transfer the file or pairing token privately to your phone. In Open Pocket, choose Import pairing file or paste the token and tap Connect to Muse.")
                copy_button.pack(anchor="w")
                save_button.pack(anchor="w")
            else:
                gadget.set("")
                if closing:
                    window.destroy()
                    return
                button.config(text="Start pairing", state="disabled" if result else "normal")
        window.after(120, refresh)

    def copy():
        window.clipboard_clear()
        window.clipboard_append(result)
        status.set("Token copied. Paste it in Open Pocket while this window is open.")
    def save():
        path = filedialog.asksaveasfilename(defaultextension=".musepair")
        if path:
            from .portable import save_token
            try:
                save_token(path, result)
            except OSError:
                messagebox.showerror("Could not save", "Choose a new file in a writable folder.")
    copy_button = ttk.Button(panel, text="Copy pairing token", command=copy)
    save_button = ttk.Button(panel, text="Save to file", command=save)
    button = ttk.Button(panel, text="Start pairing", command=toggle)
    button.pack(anchor="w")
    window.protocol("WM_DELETE_WINDOW", close)
    window.after(120, refresh)
    window.mainloop()
