# LazyDownloader

-----------------------------

LazyDownloader is a lightweight, minimalist program that allows you to download videos/music from most platforms.

### Dependencies and Libraries

-----------------------------
The [yt-dlp](https://github.com/yt-dlp/yt-dlp) library is used to work, [PySide6](https://pypi.org/project/PySide6/) for display, and for it to work you need FFmpeg

### Usage

-----------------------------
To use, just paste the link into the input field and click the download button

You will also be asked to set the installation folder, which will be saved the next time you open the program.

#### Language
Supports English and Russian languages. Switch from top right.

#### Format and quality
Supports `.mp4` and `.mp3` save format (only `.mp3` for some media resources).
The choice of quality depends on the selected format.

### Demonstration

-----------------------------
![demo.png](demo/demo.png)
![demo_search.png](demo/demo_search.png)

### Installation

-----------------------------

#### Windows
1. Go to [Releases](https://github.com/ProxyDDDer/LazyDownloader/releases)
2. Install the latest release (`.zip`)
3. Unzip wherever you want
4. Run `LazyDownloader.exe`
5. **Enjoy!!!**

#### Manual
```bash
git clone <url>
cd LazyDownloader
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

### AI

-----------------------------
AI was used to create this repository.