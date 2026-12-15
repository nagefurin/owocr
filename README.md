<div align="center">
<img alt="" src="https://raw.githubusercontent.com/AuroraWright/owocr/refs/heads/master/owocr/data/icon.png" height="128" style="border-radius: 100%;">
<h1>OwOCR</h1>
</div>

OwOCR is a text recognition tool that continuously scans for images and performs OCR (Optical Character Recognition) on them. Its main focus is Japanese, but it works for many other languages. Supported image inputs include PNG, JPEG, BMP, GIF, WebP, AVIF, and JPEG XL.

## Demo

### Visual novel

https://github.com/user-attachments/assets/f2196b23-f2e7-4521-820a-88c8bedb9d8e

### Manga

https://github.com/user-attachments/assets/f061854d-d20f-43e8-8c96-af5a0ea26f43

## Installation/basic usage (easy Windows/macOS packages)

Easy to install Windows and macOS packages can be downloaded [here](https://github.com/AuroraWright/owocr/releases).
- On Windows, just extract the zip anywhere and double click on "owocr".
- On macOS, just double click on the dmg and drag the owocr app to the Application folder, like most macOS apps. You will be asked to grant two permissions to owocr the first time it starts (Accessibility and Screen Capture), just follow the prompts to do so.
- A "Log Viewer" window will shop up, showing information messages. A tray icon in the macOS menu bar/Windows task bar will show up. You can close the log viewer if you want.
- By default owocr monitors the clipboard for images and outputs recognized text back to the clipboard. You can change this from the configuration, accessible from the tray icon.
- With a left click on the tray icon you can pause/unpause on Windows, from the right click menu (left click on macOS) you can change the engine, pause/unpause, change the screen capture area selection, take a screenshot of the selected screen/window, launch the configuration, and reopen the log viewer if you closed it. The icon will be dimmed to show when owocr is paused.
- In these versions the engines included by the release build are already available, so you don't need to install anything else for those engines. The Windows portable build includes the CPT-flex, CharSpot, and PP-OCRv6 Manga inference packages; their model weights are downloaded separately when needed. For a Python installation, Hayai OCR, Manga OCR CPT-flex, CharSpot, and PP-OCRv6 Manga are optional extras: `pip install "owocr[hayaiocr]"`, `pip install "owocr[mangaocrcpt]"`, `pip install "owocr[charspot]"`, and `pip install "owocr[ppocrv6manga]"`.

### Portable Windows ZIP (this fork)

For the Windows ZIP built by this fork, keep the `config` folder beside `owocr.exe` and the `data` folder. When this portable `config` contains any files or subfolders, OWOCR uses it for `owocr_config.ini` and its default OCR model/cache directories. Hugging Face, Torch, and EasyOCR model caches are redirected there as well.

If the portable `config` is empty, OWOCR reuses the user-level `%USERPROFILE%\.config` folder when that folder already contains data. If neither location has data, a fresh packaged install starts with the executable-side `config`, so configuration and models can stay with the ZIP when you move it. Python/pip installs continue to use the user-level configuration directory.

## Installation (terminal+Python, all operating systems)

OwOCR has been tested on Python 3.11 to 3.14. It can be installed with `pip install owocr` after you install Python. You also need to have one or more OCR engines, check the list below for instructions. I recommend installing at least Google Lens on any operating system, and OneOCR if you are on Windows. Bing is pre-installed, Apple Vision and Live Text come pre-installed on macOS. Hayai OCR, Manga OCR CPT-flex, CharSpot, and PP-OCRv6 Manga are optional local engines.

## Usage (terminal)

```shell
owocr
```

This default behavior monitors the clipboard for images and outputs recognized text back to the clipboard.

```shell
owocr_config
```

This opens the interface where you can change all the options.

From the terminal window you can pause/unpause with `p` or terminate with `t`/`q`, switch between engines with `s` or the engine-specific keys (from the engine list below).\
The tray icon can also be used as explained above.\
All command-line options and their descriptions can be viewed with: `owocr -h`.

## Main features

- Multiple input sources: clipboard, folders, websockets, unix domain socket, screen capture, OBS
- Multiple output destinations: clipboard, text files, and websockets
- Integrates well with Windows, macOS and Linux, supporting operating system features like notifications and a tray icon
- Capture from specific screen areas, windows, of areas within windows (window capture is only supported on Windows/macOS/Wayland). This also tries to capture entire sentences and filter all repetitions. If you use an online engine like Lens I recommend setting a secondary local engine (OneOCR on Windows, Apple Live Text on macOS and meikiocr on Linux). With this "two pass" system only the changed areas are sent to the online service, allowing for both speed and accuracy
- Control from the tray icon or the terminal window
- Control from anywhere through keyboard shortcuts: you can set hotkeys for pausing, switching engines, taking a screenshot of the selected screen/window and changing the screen capture area selection
- Read from a unix domain socket `/tmp/owocr.sock` on macOS/Linux
- Furigana filter, works by default with Japanese text (both vertical and horizontal)

## Manual configuration

The configuration file for a Python/pip install is stored in `~/.config/owocr_config.ini` on Linux/macOS, or `%USERPROFILE%\.config\owocr_config.ini` on Windows.\\
A sample config file is available at: [owocr_config.ini](https://raw.githubusercontent.com/AuroraWright/owocr/master/owocr_config.ini)

## Notes about Linux support

While I've done all I could to support Linux (specifically Wayland), not everything might work with all setups. Specifically:

- There are two ways of reading images from and writing text to the clipboard on Wayland. One requires a compositor which supports the extension "ext-data-control" and this should work out of the box with owocr by default. [ext_data_control compatibility chart](https://wayland.app/protocols/wayland-protocols/336#compositor-support) (worth noting GNOME/Mutter doesn't support it, but e.g. KDE/KWin does).\
The alternative is through `wl-clipboard` (preinstalled in most distributions), but this will try to steal your focus constantly (due to Wayland's security design), limiting usability.\
To switch to wl-clipboard, enable `wayland_use_wlclipboard` in `owocr_config` -> Advanced.
- Reading from screen capture works on Wayland. The way it's designed is that your monitor/monitor selection/window selection in the operating system popup counts as a "virtual screen" to owocr.\
By default the automatic coordinate selector will be launched to select one/more areas, as explained above.\
Using "whole screen" 1 in the configuration/`owocr -r=screencapture -sa=screen_1` will use the whole selection.\
Using manual window names is not supported and will be ignored.
- Keyboard combos/keyboard inputs in the coordinate selector might not work on Wayland. From my own testing they work on KDE (if you enable keyboard access in "Legacy X11 App Support" under "Application Permissions") but not GNOME. A workaround involves running pynput with the uinput backend, but this requires exposing your input devices (they will be accessible without root):\
`sudo chmod u+s $(which dumpkeys)`\
`sudo usermod -a -G $(stat -c %G /dev/input/event0) $(whoami)`\
Then launch owocr with: `PYNPUT_BACKEND_KEYBOARD=uinput owocr -r screencapture` or add `PYNPUT_BACKEND_KEYBOARD=uinput` to your environment variables.
- The tray icon requires installing [this extension](https://extensions.gnome.org/extension/615/appindicator-support) on GNOME (works out of the box on KDE)
- X11 partially works but uses more resources for scanning the clipboard and doesn't support window capturing at all (only screens/screen selections).

## Supported engines

### Local
- Chrome Screen AI - **Recommended** - Possibly the best local engine to date. Setup will be done automatically, but you can also manually download the zip for your operating system from [this link](https://chrome-infra-packages.appspot.com/p/chromium/third_party/screen-ai) and extract it to the `C:/Users/yourusername/.config/screen_ai` folder (Windows) or the `~/.config/screen_ai` folder (macOS/Linux). → Terminal: install with `pip install "owocr[screenai]"`, key: `j`
- OneOCR - **Windows 10/11 only - Recommended** - One of the best local engines to date. On Windows 11, setup will be done automatically if you have Snipping Tool from the Microsoft Store (it's installed by default). On Windows 10 you need to copy 3 system files from Windows 11 to use it, refer to the readme [here](https://github.com/AuroraWright/oneocr). It can also be used by installing oneocr on a Windows virtual machine and running the server there (`oneocr_serve`) and specifying the IP address of the Windows VM/machine in the config file. → Terminal: install with `pip install "owocr[oneocr]"`, key: `z`
- Apple Live Text (VisionKit framework) - **macOS only - Recommended** - One of the best local engines to date. It should be the same as Vision except that in Sonoma Apple added vertical text reading. → Terminal key: `d`
- Apple Vision framework - **macOS only** - Older version of Live Text. → Terminal key: `a`
- [meikiocr](https://github.com/rtr46/meikiocr) - **Recommended** - Comparable to OneOCR in accuracy and CPU latency. It's limited to 64 text lines and 48 characters per line. → Terminal: install with `pip install "owocr[meikiocr]"`, if you have a Nvidia GPU you can do `pip uninstall onnxruntime && pip install onnxruntime-gpu` which makes it the fastest OCR available. Key: `k`
- [NDLOCR-Lite](https://github.com/ndl-lab/ndlocr-lite) - An engine from the Japanese National Diet Library's Lab, mostly suited to documents and book scans. → Terminal: install with `pip install "owocr[ndlocrlite]"`, Key: `h`
- [Manga OCR](https://github.com/kha-white/manga-ocr) (with optional [comic-text-detector](https://github.com/dmMaze/comic-text-detector) as segmenter) → Terminal: install with `pip install "owocr[mangaocr]"`, keys: `m` (regular, ideal for small text areas), `n` (segmented, ideal for manga panels/larger images with multiple text areas)
- [Manga OCR CPT-flex](https://github.com/muscgab/manga-ocr-CPT) → Terminal: install with `pip install "owocr[mangaocrcpt]"`, key: `c`. Recognizes cropped Japanese text regions; it does not detect text boxes or return coordinates.
- [CharSpot OCR](https://github.com/muscgab/manga-ocr-charspot) → Terminal: install with `pip install "owocr[charspot]"`, key: `x`. Select `model = small` (default, more accurate) or `model = nano` (smaller and faster) in `[charspot]`. It runs through ONNX Runtime on the CPU and returns character-level boxes for cropped Japanese manga text regions; run a text-box detector before using it on a full page.
- [PP-OCRv6 Manga](https://huggingface.co/Kellenok/PP-OCRv6_manga) → Terminal: install with `pip install "owocr[ppocrv6manga]"`, key: `f`. Full-page Japanese/Chinese manga and anime OCR with text detection and line recognition. Runs on the CPU through OpenVINO and returns line-level text and bounding boxes. In `[ppocrv6manga]`, choose `precision = fp16` (default, ~11.6 MB models) or `fp32` (~23 MB). Optionally set `use_lm = True` to download the experimental character n-gram language model (+3.55 MB); it is off by default because the author does not recommend it for normal production use. The models and LM are Apache-2.0 licensed.
- [Hayai OCR](https://github.com/NopeNopeGuy/hayai-ocr) → Terminal: install with `pip install "owocr[hayaiocr]"`, key: `y`. Hayai OCR v2.7 Supernova is the default model for cropped Japanese, Chinese, Korean, and English text regions, including multi-line manga crops. For ONNX Runtime, install `pip install "owocr[hayaiocr-onnx]"` (CPU) or `pip install "owocr[hayaiocr-onnx-gpu]"` (NVIDIA GPU). LiteRT remains available for the older v2 model.
- WinRT OCR: **Windows 10/11 only** - It can also be used by installing winocr on a Windows virtual machine and running the server there (`winocr_serve`) and specifying the IP address of the Windows VM/machine in the config file. → Terminal: install with `pip install "owocr[winocr]"`, key: `w`
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) → Terminal: install with `pip install "owocr[easyocr]"`, key: `e`
- [RapidOCR](https://github.com/RapidAI/RapidOCR) → Terminal: install with `pip install "owocr[rapidocr]"`, key: `r`

### Cloud
- Google Lens - **Recommended** - Arguably the best OCR engine to date. → Terminal: install with `pip install "owocr[lens]"`, key: `l`
- Bing - **Recommended** - Close second best. → Terminal key: `b`
- Google Vision - You need a service account .json file named google_vision.json in `user directory/.config/` → Terminal: install with `pip install "owocr[gvision]"`, key: `g`
- Azure Document Intelligence - You need to specify an api key and an endpoint in the config file → Terminal: install with `pip install "owocr[azure]"`, key: `v`
- OCRSpace - You need to specify an api key in the config file. → Terminal key: `o`

## Links

<a href="https://pypi.org/project/owocr">
	<img alt="Available on PyPI" title="Available on PyPI" src="https://img.shields.io/pypi/v/owocr?label=pypi&color=ffd242">
</a>

## Acknowledgments

This uses code from/references these people/projects:
- Viola for working on the Google Lens implementation (twice!) and helping with the pyobjc VisionKit code!
- @rtr46 for contributing a big overhaul allowing for coordinate support and JSON output, and for the initial Chrome Screen AI implementation!
- @bpwhelan for contributing code for other language support and for his ideas (like two pass processing) originally implemented in the Game Sentence Miner fork of owocr
- @bropines for the Bing code ([Github issue](https://github.com/AuroraWright/owocr/issues/10))
- @ronaldoussoren for helping with the pyobjc VisionKit code
- [Manga OCR](https://github.com/kha-white/manga-ocr) for inspiring and being the project owocr was originally derived from
- [Hayai OCR](https://github.com/NopeNopeGuy/hayai-ocr) for the optional Hayai OCR engine integration (Apache-2.0)
- [muscgab/manga-ocr-CPT](https://github.com/muscgab/manga-ocr-CPT) for the Manga OCR CPT-flex inference package (Apache-2.0; model weights are separately licensed CC BY-NC-SA 4.0)
- [muscgab/manga-ocr-charspot](https://github.com/muscgab/manga-ocr-charspot) for the CharSpot inference packages (Apache-2.0; model weights are separately licensed CC BY-NC-SA 4.0)
- [Kellenok/PP-OCRv6_manga](https://huggingface.co/Kellenok/PP-OCRv6_manga) for the Japanese/Chinese manga text detection and recognition models (Apache-2.0)
- [Mokuro](https://github.com/kha-white/mokuro) for the comic text detector integration code
- [ocrmac](https://github.com/straussmaximilian/ocrmac) for the Apple Vision framework API
- [ccylin2000_lipboard_monitor](https://github.com/vaimalaviya1233/ccylin2000_lipboard_monitor) for the Windows clipboard polling code
- vicky for the demo videos in this readme!
- nao for the awesome icon!
- [Steffo](https://github.com/Steffo99) for all his help in automating packaging/distribution with Github Actions!
- [kamperemu](https://github.com/kamperemu) for the OBS source implementation!
- [KamWithK](https://github.com/KamWithK) and [Manhhao](https://github.com/Manhhao) for improving the Wayland mss shim to not require python-dbus and for session persistence


### CharSpot notes

CharSpot is loaded lazily and uses the authors' ONNX Runtime CPU packages; it does not install or require PyTorch or CUDA. The selected model is downloaded on first OCR use. Small and Nano are kept in separate model folders, and only the selected variant is downloaded. Leave `charspot_path` blank to use OwOCR's dedicated CharSpot Hugging Face cache, or set it to a root folder; the selected model is stored in its `small` or `nano` subfolder. The download includes the upstream license and notice files.

Small is the accuracy-first choice; Nano is much smaller and faster, with a modest accuracy trade-off. Both recognize cropped Japanese manga text boxes and return per-character boxes and confidence scores. They do not detect text boxes on full manga pages, and the authors note weaker results on rough handwriting and horizontal text. The inference code is Apache-2.0; the model weights are CC BY-NC-SA 4.0, so commercial use requires separate permission. Model weights are downloaded at runtime and are not bundled with the portable executable.

### Hayai OCR notes

Hayai OCR is loaded lazily, so installing plain `owocr` does not add the PyTorch/transformers stack. Install the optional extra when you want the engine:

    pip install "owocr[hayaiocr]"

For the ONNX Runtime backend:

    pip install "owocr[hayaiocr-onnx]"       # CPU
    pip install "owocr[hayaiocr-onnx-gpu]"   # NVIDIA GPU

For the older LiteRT backend:

    pip install "owocr[hayaiocr-litert]"

The adapter exposes one `Hayai OCR` engine (key: `y`). It defaults to Hayai OCR v2.7 Supernova from `JustANormalTinkerer/hayai-ocr-v2.7-supernova`. In `[hayaiocr]` configuration, `hayaisupernova_path` selects the v2.7 model repository or local model directory. Set `use_v25 = True`, `use_v2 = True`, or `use_v1 = True` to select the older v2.5-nova, v2, or v1 checkpoint instead.

Hayai OCR 2.4.0 or newer is required for v2.7 Supernova. The model uses crop-level recognition for Japanese, Chinese, Korean, and English; it is intended for cropped dialogue, narration, and sound-effect regions. Run a text/bubble detector first for full comic pages. Hayai can return multiple lines in one pass, but does not provide image coordinates through this API, so OwOCR JSON output and two-pass secondary-engine use are not enabled for this engine.

The default backend for v2.7 Supernova is PyTorch. Set `use_onnx = True` in the `[hayaiocr]` section to use ONNX Runtime instead; `use_onnx = False` (the default) keeps PyTorch. ONNX is only supported for Supernova, not the older v2.5, v2, or v1 checkpoints. The generic `backend` setting is deprecated; old `backend = onnx` configurations are still recognized when neither model-specific switch is present. Its adaptive patch selection defaults to `auto`; leave `max_num_patches = 0` to use that model default. The model card recommends keeping the repetition penalty at 1.0.

When `use_onnx = True`, the exported weights are hosted separately in `JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx`. On first initialization, OwOCR downloads the **complete ONNX repository** (all available precision variants: `int8`, `int4`, `fp16`, and `fp32`) into the Hugging Face cache. The default `onnx_precision = int8` selects the INT8 files for inference; you can change this setting later and switch precision without downloading another model variant. The first download is larger because it includes every precision. The single `onnx_model_path` setting accepts either a Hugging Face repository ID or a local export directory. A complete local directory is used directly; if the directory is missing or incomplete, OwOCR downloads the complete repository into that directory, including all four precision variants. This also works with a new directory path that does not exist yet. The directory must contain the ONNX runtime metadata and prefill/decode files for `fp32`, `fp16`, `int8`, and `int4`. Leave it blank to use the default repository and Hugging Face cache. ONNX is v2.7 Supernova-only.

LiteRT is available for the older Hayai v2 model, not v2.7 Supernova or v2.5 Nova. Set `use_litert = True` to select LiteRT; it automatically selects the v2 checkpoint, so you do not also need to set `use_v2 = True`. Set `litert_model_path` to the `litert_exports` parent directory. The OwOCR `litert_quant` setting selects the variant: `float` uses the `none` folder, `wi8` uses `wi8_afp32`, and `wi4` uses `wi4`. For example:

    [hayaiocr]
    use_litert = True
    litert_quant = wi8
    litert_model_path = C:\Users\yourusername\.config\owocr\hayailitert\litert_exports
    litert_threads = 0

The generic `backend` setting is deprecated. Old `backend = litert` configurations are still recognized when neither `use_onnx` nor `use_litert` is present.

Hayai v2/v2.5 uses Google's `google/siglip2-base-patch16-naflex` processor/config in addition to the Hayai checkpoint. By default this dependency is loaded through the Hugging Face cache. To keep older local models portable, set `siglip2_path` to a local directory containing the SigLIP2 processor/config files. OwOCR redirects Hayai's fixed SigLIP2 repository reference to that directory only while constructing Hayai, so other Hugging Face-backed engines keep their own cache behavior.

For example:

    [hayaiocr]
    hayainova_path = C:\Users\yourusername\.config\owocr\hayainova
    use_v25 = True
    siglip2_path = C:\Users\yourusername\.config\owocr\siglip2
    compile = False

The local SigLIP2 directory should contain the small processor/config files from `google/siglip2-base-patch16-naflex` (such as `config.json`, `preprocessor_config.json`, and the tokenizer files). The large `model.safetensors` file from the standalone SigLIP2 repository is not required by Hayai because the vision weights are already part of the Hayai checkpoint.

When a local Hayai model directory contains custom code modules named `modeling_hayai*.py` or `configuration_hayai*.py`, OwOCR loads those files directly from that directory instead of copying them into Transformers' `HF_MODULES_CACHE`. No separate `hayai-modules` cache directory is required for local Hayai models.

### Manga OCR CPT-flex notes

Manga OCR CPT-flex is loaded lazily, so installing plain `owocr` does not install its inference dependencies. Install the optional extra when you want the engine:

    pip install "owocr[mangaocrcpt]"

In `[mangaocrcpt]`, set `pretrained_model_name_or_path` to either the Hugging Face repository `muscgab/manga-ocr-base-CPT-flex` or an existing local model directory. This uses the model path directly; there is no separate CPT-specific cache or automatic portable model-folder setting. The `backend` option accepts `auto`, `cuda`, or `plain`, `decoder` accepts `fp32` or `fp16`, and `force_cpu` can be enabled to disable GPU use.

The engine recognizes a cropped text region and does not perform text detection or produce bounding boxes. Use a separate detector/cropper for full manga panels. The inference package is Apache-2.0. The model weights are distributed separately under CC BY-NC-SA 4.0; commercial use requires separate permission. Model weights are not bundled with the portable executable.

### MeikiOCR model paths

MeikiOCR's upstream loader normally downloads its three ONNX files from Hugging Face. OwOCR's `meikiocr_path` now has two explicit behaviors:

- When the directory contains all three ONNX files directly, OwOCR loads them as local files and does not contact Hugging Face.
- Otherwise, OwOCR directs MeikiOCR's Hugging Face Hub cache to the configured path. The existing portable layout remains compatible: when `meikiocr_path` is an HF_HOME-style root, cache files live under its `hub` subdirectory. Any missing models are downloaded into that configured cache, not the shared cache used by other engines.

Leave `meikiocr_path` blank to use the normal shared Hugging Face cache. The three files are `meiki.text.detect.v0.1.960x544.onnx`, `meiki.text.rec.v0.960x32.onnx`, and `meiki.text.rec.v0.vertical.32x480.onnx`.

### Portable local model paths

The following local engines accept configurable model/resource paths in `owocr_config.ini`, which makes moving an OwOCR setup between Windows installs easier:
- `mangaocr` / `mangaocrs`: `comictextdetector_path`
- `screenai`: `screenai_path`
- `oneocr`: `oneocr_path`
- `meikiocr`: `meikiocr_path` (local ONNX model directory or dedicated Hugging Face cache root)
- `hayaiocr`: `onnx_model_path` (local ONNX export/download directory for Supernova)
- `charspot`: `charspot_path` (root directory with separate `small` and `nano` model folders)

Leave these settings blank to retain the existing default locations.