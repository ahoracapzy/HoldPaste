# Contributing to HoldPaste

Thanks for helping! The project is small on purpose: a simple notepad for texts you paste often.

## Ways to help
- **Report a bug or idea:** open an [issue](../../issues). Say your Windows version and what you pressed.
- **Translate:** every language is one file in `holdpaste/lang/`. Copy `en.py`, translate the values, keep the keys. `python -m unittest discover -s tests` checks that no key is missing.
- **Code:** keep changes small and readable. No keyboard hooks and no extra network requests: privacy is the main promise of this app.

## Run from source (Windows, Python 3.10+)
```
pip install -r requirements.txt
python run_holdpaste.py
```

## Run the tests
```
python -m unittest discover -s tests -v
```
`tests/test_gui_mock.py` runs the window code against a pretend tkinter, so it works anywhere. To see the real windows on Windows, run `python tools/smoke_gui.py`.

## Security
Please report security problems privately. See [SECURITY.md](SECURITY.md).
