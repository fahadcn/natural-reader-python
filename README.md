# NaturalReader

A lightweight desktop text-to-speech reader for Windows. NaturalReader extracts text from common document formats, displays it by paragraph, and reads it aloud using Microsoft Edge neural voices.

## Features

- Read PDF, DOCX, Markdown, and plain-text files
- Render PDF pages in the original viewer
- Choose from available Edge TTS voices
- Adjust speech speed
- Play the whole document or start from a selected paragraph
- Pause, resume, and stop playback
- Move between paragraphs or jump to a paragraph number
- Change displayed text size
- Show playback progress and the currently active paragraph

## Supported File Types

- `.pdf` - PDF documents
- `.docx` - Microsoft Word documents
- `.md` - Markdown files
- `.txt` - Plain-text files

Scanned PDFs that contain only images may not have extractable text unless OCR has already been applied.

## Requirements

- Windows
- Python 3.11 recommended
- Internet connection for Edge TTS voice generation
- `pygame` audio support

## Installation

Create an environment with Python 3.11:

```bat
conda create -n natural-reader python=3.11 -y
conda activate natural-reader
```

Install the dependencies `pygame` packages:

```bat
python -m pip install -r E:\natural_reader\requirements.txt -i 
```
or for Aliyun chinese mirror

```bat
python -m pip install -r E:\natural_reader\requirements.txt -i https://mirrors.aliyun.com/pypi/simple
```

If Aliyun is unavailable, use USTC:

```bat
python -m pip install -r E:\natural_reader\requirements.txt -i https://pypi.mirrors.ustc.edu.cn/simple
```

## Run

From the project directory:

```bat
python main.py
```

You can also start the application with:

```bat
python app.py
```

## Usage

1. Click **Open File** and select a supported document.
2. Select a voice and speech speed.
3. Click **Play All** to read the document.
4. Click a paragraph and choose **Play From Here** to begin at that paragraph.
5. Use **Pause**, **Stop**, and the paragraph navigation controls during playback.
6. Use **View Original** to open a separate document viewer.

## Project Structure

```text
natural_reader/
|-- app.py             Main Tkinter application window
|-- constants.py       Voices, rates, colors, and UI settings
|-- extractor.py       Text extraction for supported file types
|-- main.py            Application entry point and package checks
|-- requirements.txt   Python dependencies
|-- tts_engine.py      Edge TTS speech synthesis wrapper
|-- viewer.py          PDF and extracted-text viewer
```

## Troubleshooting

### `pygame` cannot be installed

Use Python 3.11 and the Aliyun or USTC mirror shown above. The default Tsinghua mirror may not list `pygame` for every Python version.


### No text is found in a PDF

The PDF may be scanned or image-only. This application extracts selectable text; it does not perform OCR.

## License

Anyone is free to use this code or part of it for any and all reason.
