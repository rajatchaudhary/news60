# News 60

Turn cricket, sports, India and world headlines or your own news into Instagram posts, Stories and 60-second vertical Reels. Use the Streamlit web app in a browser or run the Windows and macOS desktop app. Neither requires Codex or ChatGPT.

## Configure Google sign-in before opening the web app

The web app stays locked until Google OpenID Connect and a nonempty email allowlist are configured. Only listed accounts with verified Google emails can enter. Google exempts basic sign-in from its [Test users restriction](https://support.google.com/cloud/answer/15549945?hl=en). Use private hosting to limit the audience. The separate desktop app runs locally without this gate.

1. Open [Google Auth Platform](https://console.cloud.google.com/auth/clients), choose a project and configure branding and audience. For personal Gmail use an external audience.
2. Create an OAuth client of type **Web application**. Register `http://127.0.0.1:8510/oauth2callback` as an authorized redirect URI. For Cloud, also register `https://YOUR-APP.streamlit.app/oauth2callback` with the actual hostname. The scheme, hostname and port must match where you open the app.
3. Locally, edit `.streamlit/secrets.toml` if it already exists. Otherwise create it from the example below. Replace the example address with your Google email. Add the client ID and client secret from Google. Use a unique cookie secret for each deployment, generated with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep all credentials out of Git, ZIPs and chat.

~~~toml
# Optional SARVAM_API_KEY belongs here above all sections.
[access]
allowed_emails = ["your-address@example.com"]

[auth]
redirect_uri = "http://127.0.0.1:8510/oauth2callback"
cookie_secret = ""
client_id = ""
client_secret = ""
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

[auth.client_kwargs]
prompt = "select_account"
~~~

4. For Community Cloud, enter the same sections in **Advanced settings → Secrets** using the deployed HTTPS redirect URI and a fresh cookie secret. Never upload the local secrets file.
5. Restart after editing secrets. Choose **Continue with Google**. Add or remove addresses in `[access].allowed_emails` and restart the server to apply changes. Access is checked on app reruns and dialog interactions, including Google token expiry. Download your work before **Account → Sign out**. Close other tabs on shared devices. Existing open sessions in other tabs can remain active.

For setup details see [Streamlit authentication](https://docs.streamlit.io/develop/api-reference/user/st.login). Use private hosting as an additional layer for sensitive media. Treat generated download links as private.

## Run the web app locally

Start in the folder containing `streamlit_app.py` and `requirements.txt`. Use Python 3.11 or newer. Python 3.13 is recommended. If a virtual environment already exists, skip its creation and install the updated dependencies.

**Windows PowerShell**

~~~powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\StartWeb.cmd
~~~

**macOS or Linux**

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run streamlit_app.py --server.address=127.0.0.1 --server.port=8510
~~~

On Debian or Ubuntu install the fonts listed in `packages.txt` with `sudo apt install fonts-dejavu-core fonts-dejavu-extra fonts-noto-core`. For local Windows or Mac Devanagari reels, install Node.js and run `npm install` in the repository. The optional Kokoro model is only used by the desktop app.

Open [News 60 locally](http://127.0.0.1:8510) on the same computer. Keep the terminal open and press Ctrl+C to stop. On Windows you can reopen the app with **StartWeb.cmd**. To check authentication and the UI offline without rendering media, run `python -m unittest test_auth test_web` inside the virtual environment.

## Host on Streamlit Community Cloud

1. Community Cloud connects to GitHub. If you use the GitLab project, create an empty GitHub repository and copy the current web version there. You can keep GitLab as the primary repository. If using a ZIP, extract it first. Commit the source files including `captions.py`, `web_studio.py`, `streamlit_app.py`, `requirements.txt`, `packages.txt` and the hidden `.streamlit/config.toml` at the repository root. Do not upload the ZIP itself, secrets, `.venv`, exports or downloaded models.
2. For a Git checkout with the web changes already **committed** on `develop`, you can push a copy using these commands. Replace YOUR_ACCOUNT with your GitHub account. The extra remote keeps the GitLab origin intact.

   ~~~sh
   git remote add github https://github.com/YOUR_ACCOUNT/news60.git
   git push github develop
   ~~~

3. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/), connect GitHub and choose **Create app**. Pick your GitHub repository, the branch containing the web files and `streamlit_app.py` as the entrypoint. Select Python 3.13 in **Advanced settings**. Streamlit installs the [Python and Linux dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) from the two dependency files.
4. Music and Microsoft voices need no API key. For Sarvam narration, set the top-level secret `SARVAM_API_KEY = "your-key"` under **Secrets**. For local use, put the same setting in `.streamlit/secrets.toml` and restart. Keep the app private if you enable a paid key. Anyone with access can use the configured voice service and consume credits. Narration sends your text to the selected provider.
5. Check app visibility, then **Deploy**. Open the resulting `.streamlit.app` URL on any device. See the [official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) for repository access and setup.

## Use the web studio

1. **Headlines** shows today in Indian Standard Time or a rolling 24 hours. Pick a desk, search and add up to six stories in order. Public results are cached for five minutes. **Refresh** checks immediately. **Custom news** accepts your own title, draft and optional photo, even if feeds are offline.
2. **Editor** lets you reorder stories and edit each headline and draft. Use **Build roundup drafts** for multiple reports. Verify and rewrite excerpts before publishing. A paragraph splits into captions automatically. Put each thought on its own line for manual control. Short drafts of up to 32 words can also appear on stills when space permits.
3. **Find related photos** searches the selected report, related coverage and supported public social feeds. Review relevance and reuse rights. Choose a cover and include additional images to rotate through the reel. Upload JPG, PNG or WebP files up to 10 MB and 20 megapixels each. Without chosen photos the app uses a graphic background.
4. **Export** offers a post and Story per headline, plus one combined vertical reel. Select music or narration, choose the text animation and review captions. Narration requires 140–175 words in total. Only **Preview audio** and **Create files** trigger media preparation.
5. Download individual files or a ZIP. Drafts, uploads and the latest download belong to the current session. Reloading the page, losing the session or restarting the server may clear them. Web exports use temporary folders and skip desktop review records. No social media posting is automatic.

The server processes one export at a time. Full HD reels are CPU and memory intensive. If the host runs out of resources, use fewer photos or run the web app locally. Voice service and publisher availability can vary by host.

## Install the desktop app on Windows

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

## Install the desktop app on a MacBook

These steps use Terminal and a local Python environment. The macOS setup has yet to be tested on Mac hardware.

1. Install the macOS universal2 installer for Python 3.13 from [Python for macOS](https://www.python.org/downloads/macos/). Open **Applications → Python 3.13** in Finder and double-click **Install Certificates.command**. Then open **Terminal** and check Python and Tk.

   ~~~sh
   python3.13 --version
   python3.13 -m tkinter
   ~~~

   Close the small Tk test window to return to Terminal. If you installed a different supported Python version (3.11 or newer), substitute its command for python3.13 below.

2. Clone the project. If macOS offers to install the command line developer tools, finish that installation and retry the clone.

   ~~~sh
   cd "$HOME"
   git clone https://gitlab.com/rajat.mkp/news60.git News60
   cd "$HOME/News60"
   ~~~

   Alternatively, download the [GitLab ZIP](https://gitlab.com/rajat.mkp/news60/-/archive/main/news60-main.zip), extract it and move the folder containing this README to your home folder as **News60**. Run the last command above to enter it.

3. Create the environment and install the dependencies. The imageio-ffmpeg package supplies FFmpeg.

   ~~~sh
   python3.13 -m venv .venv
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install -r requirements.txt
   ~~~

4. Launch News 60. Use these two commands each time you reopen it.

   ~~~sh
   cd "$HOME/News60"
   .venv/bin/python sports.py
   ~~~

   Keep Terminal open while using the app. Check that headlines load, try **Preview music** and click **Open exports** to open the output folder in Finder.

5. For optional Kokoro narration and Devanagari captions, install [Node.js LTS](https://nodejs.org/) for your Mac. Open a fresh Terminal window and run the following once.

   ~~~sh
   cd "$HOME/News60"
   npm install
   .venv/bin/python get_model.py
   ~~~

6. To update a Git installation, close News 60 and run the following. Repeat step 5 if you use the optional features.

   ~~~sh
   cd "$HOME/News60"
   git pull --ff-only
   .venv/bin/python -m pip install -r requirements.txt
   ~~~

## Desktop audio and Hindi captions

- **Windows setup for offline Kokoro narration and Devanagari captions.** Install [Node.js LTS](https://nodejs.org/) with npm. Reopen PowerShell or File Explorer and run **OptionalVoices.cmd** after the base installation. It installs the Node dependencies and downloads the Kokoro model from Hugging Face. The script checks the model files against the hashes in get_model.py. Keep the model and node_modules folders alongside the app.
- **Microsoft voices.** Select a presenter in the Soundtrack menu. Preview and export send the script to Microsoft over the internet.
- **Sarvam AI.** Open **Sarvam voices** and click **Play sample** for public examples. For custom text, obtain a [Sarvam API key](https://indus.sarvam.ai/key-management), enter it in the masked field and select **Use key**. The key lasts for the session. The app also reads SARVAM_API_KEY from the environment. Custom synthesis sends text to Sarvam and may use credits. Keep credentials out of Git.
- For Hinglish, write Hindi in Devanagari and English in Latin letters. Review the wording and pronunciation before export.

## Create a post or Reel on desktop

1. Select **Today** or **Last 24 hours** and a section. Click headlines to select them in order. Switching sections keeps your selections.
2. Use **Build drafts** for editable article excerpts. Choose a story in the menu to review its text. Verify facts, rewrite excerpts and edit the headline as needed. Narrated Reels use 140–175 words across the selected stories.
3. Use **Related photos** to review thumbnails, open the original articles or Bluesky posts and select a cover. Check reuse rights before publishing. Turn off **Source photos** for illustrations.
4. Select a soundtrack and the outputs you want. Click **Export** and then **Open exports**.

Each selected headline can produce a 1080 × 1350 post and a 1080 × 1920 Story. A Reel combines the selection into one 1080 × 1920 MP4. Multiple headlines enable the story counter.

## Files and updates

- **Sports exports** contains the generated media. **Review records** holds the scripts, source links and photo references. Both are local to the computer. Back them up separately when moving devices.
- For a Windows Git checkout, close the app, run the following commands and rerun OptionalVoices.cmd if you use those features.

  ~~~powershell
  git pull --ff-only
  .\Install.cmd
  ~~~

- For a ZIP installation, extract the new release into a fresh folder and repeat setup. Keep the previous exports and review records if you need them.

## Windows troubleshooting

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
