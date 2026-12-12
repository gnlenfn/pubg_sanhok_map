from pynput import keyboard

ESC_KEY = keyboard.HotKey.parse("<esc>")[0]


def listen(root, actions, cancel):
    # Match modifiers exactly so Alt+F9 cannot also invoke F9.
    modifiers = {keyboard.Key.alt, keyboard.Key.ctrl, keyboard.Key.shift, keyboard.Key.cmd}
    pressed = set()

    def press(key):
        key = listener.canonical(key)
        if key in pressed:
            return
        pressed.add(key)
        if key == ESC_KEY:
            root.after(0, cancel)
            return
        for keys, action in actions.items():
            if key in keys and keys <= pressed and not (pressed - keys) & modifiers:
                root.after(0, *action)
                break

    def release(key):
        pressed.discard(listener.canonical(key))

    listener = keyboard.Listener(on_press=press, on_release=release)
    listener.start()
    return listener
