# News 60

A Windows desktop app for turning sports, India and world headlines into Instagram posts, Stories and 60-second vertical Reels. Choose music or narration, edit the text and review photos before exporting. Codex and ChatGPT are optional development tools. The app runs independently.

## Install on Windows

1. Use a 64-bit Windows 10 or 11 computer with internet access. Install [Python for Windows](https://www.python.org/downloads/windows/) (3.11 or newer, recommended 3.13 x64). Include pip, the Python launcher and Tcl/Tk. Select **Add Python to PATH** if offered.
2. Download the [GitLab repository ZIP](https://gitlab.com/rajat.mkp/news60/-/archive/main/news60-main.zip) and extract the entire folder to a writable location such as Documents. Alternatively, install [Git for Windows](https://git-scm.com/download/win) and clone the repository.

   ~~~powershell
   git clone https://gitlab.com/rajat.mkp/news60.git News60
   cd News60
   ~~~

3. Open the folder containing this README and double-click **Install.cmd**. It creates a local .venv, installs the packages in requirements.txt and checks that the app can start. The first installation downloads FFmpeg through imageio-ffmpeg.
4. When setup reports success, press a key and double-click **Start.cmd**. Use Start.cmd each time you open the app.
5. Check that the headline list loads. Choose a soundtrack and click **Preview music** to test playback. The six music tracks run locally.

You can also run the scripts from PowerShell in the repository folder.

~~~powershell
.\Install.cmd
.\Start.cmd
~~~

## Optional audio and Hindi captions

- **Offline Kokoro narration and Devanagari captions.** Install [Node.js LTS](https://nodejs.org/) with npm. Reopen PowerShell or File Explorer and run **OptionalVoices.cmd** after the base installation. It installs the Node dependencies and downloads the Kokoro model from Hugging Face. The script checks the model files against the hashes in get_model.py. Keep the model and node_modules folders alongside the app.
- **Microsoft voices.** Select a presenter in the Soundtrack menu. Preview and export send the script to Microsoft over the internet.
- **Sarvam AI.** Open **Sarvam voices** and click **Play sample** for public examples. For custom text, obtain a [Sarvam API key](https://indus.sarvam.ai/key-management), enter it in the masked field and select **Use key**. The key lasts for the session. The app also reads SARVAM_API_KEY from the environment. Custom synthesis sends text to Sarvam and may use credits. Keep credentials out of Git.
- For Hinglish, write Hindi in Devanagari and English in Latin letters. Review the wording and pronunciation before export.

## Create a post or Reel

1. Select **Today** or **Last 24 hours** and a section. Click headlines to select them in order. Switching sections keeps your selections.
2. Use **Build drafts** for editable article excerpts. Choose a story in the menu to review its text. Verify facts, rewrite excerpts and edit the headline as needed. Narrated Reels use 140–175 words across the selected stories.
3. Use **Related photos** to review thumbnails, open the original articles or Bluesky posts and select a cover. Check reuse rights before publishing. Turn off **Source photos** for illustrations.
4. Select a soundtrack and the outputs you want. Click **Export** and then **Open exports**.

Each selected headline can produce a 1080 × 1350 post and a 1080 × 1920 Story. A Reel combines the selection into one 1080 × 1920 MP4. Multiple headlines enable the story counter.

## Files and updates

- **Sports exports** contains the generated media. **Review records** holds the scripts, source links and photo references. Both are local to the computer. Back them up separately when moving devices.
- For a Git checkout, close the app, run the following commands and rerun OptionalVoices.cmd if you use those features.

  ~~~powershell
  git pull --ff-only
  .\Install.cmd
  ~~~

- For a ZIP installation, extract the new release into a fresh folder and repeat setup. Keep the previous exports and review records if you need them.

## Troubleshooting

- **Python or Tkinter errors.** Run the commands below. A small Tk window should open. If needed, modify your Python installation to include Tcl/Tk and pip, then rerun Install.cmd.

  ~~~powershell
  python --version
  python -m tkinter
  ~~~

- **No headlines.** Check internet access, click Refresh and try Last 24 hours. The status line identifies unavailable feeds.
- **Missing model or Node errors.** Check that node and npm are on PATH and rerun OptionalVoices.cmd. Windows fonts used by the layouts include Arial, Impact and Nirmala UI.
- **Startup failure.** Open PowerShell in the project folder and run the app directly to see the error.

  ~~~powershell
  .\.venv\Scripts\python.exe sports.py
  ~~~
