using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Xml.Linq;
using Microsoft.Win32;

namespace DysmantleUkrainian
{
    internal static class SteamGame
    {
        internal const string LaunchUri = "steam://launch/846770/dialog";
        internal const string WorkshopUri = "https://steamcommunity.com/sharedfiles/filedetails/?id=3357092855";

        internal static string Find()
        {
            var roots = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var registryPath in new[] {
                @"HKEY_CURRENT_USER\Software\Valve\Steam",
                @"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam",
                @"HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam"
            })
            {
                string path;
                try
                {
                    path = Registry.GetValue(registryPath, "SteamPath", null) as string
                        ?? Registry.GetValue(registryPath, "InstallPath", null) as string;
                }
                catch (SecurityException) { continue; }
                catch (UnauthorizedAccessException) { continue; }
                if (!String.IsNullOrEmpty(path)) roots.Add(path);
            }
            roots.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Steam"));
            foreach (var root in roots.ToArray())
            {
                var config = Path.Combine(root, "steamapps", "libraryfolders.vdf");
                if (!File.Exists(config)) continue;
                foreach (Match entry in Regex.Matches(File.ReadAllText(config), @"""(?:path|\d+)""\s*""([^""]+)"""))
                {
                    var path = entry.Groups[1].Value.Replace(@"\\", @"\");
                    if (Path.IsPathRooted(path)) roots.Add(path);
                }
            }
            foreach (var drive in DriveInfo.GetDrives().Where(d => d.DriveType == DriveType.Fixed))
            {
                roots.Add(Path.Combine(drive.Name, "SteamLibrary"));
                roots.Add(Path.Combine(drive.Name, "Steam"));
            }
            foreach (var root in roots)
            {
                var apps = Path.Combine(root, "steamapps");
                var manifest = Path.Combine(apps, "appmanifest_846770.acf");
                if (!File.Exists(manifest)) continue;
                var dir = Regex.Match(File.ReadAllText(manifest), @"""installdir""\s*""([^""]+)""");
                if (!dir.Success || dir.Groups[1].Value.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0
                    || dir.Groups[1].Value == "." || dir.Groups[1].Value == "..") continue;
                var candidate = Path.Combine(apps, "common", dir.Groups[1].Value);
                if (File.Exists(Path.Combine(candidate, "DYSMANTLE.exe"))
                    && File.Exists(Path.Combine(candidate, "prog.xml"))) return candidate;
            }
            return "";
        }

        internal static string Version(string folder)
        {
            if (String.IsNullOrWhiteSpace(folder) || !Directory.Exists(folder)
                || !File.Exists(Path.Combine(folder, "DYSMANTLE.exe"))
                || !File.Exists(Path.Combine(folder, "data-windows.pak")))
                throw new InvalidDataException("Вибери папку встановленої гри DYSMANTLE.");
            var config = Path.Combine(folder, "prog.xml");
            if (!File.Exists(config)) throw new InvalidDataException("У папці гри відсутній prog.xml.");
            var game = XDocument.Load(config).Descendants("node")
                .FirstOrDefault(n => (string)n.Attribute("program_id") == "DYSMANTLE");
            var version = game == null ? null : (string)game.Attribute("version");
            if (String.IsNullOrEmpty(version)) throw new InvalidDataException("Не вдалося визначити версію гри.");
            return version;
        }

        internal static bool IsRunning()
        {
            var processes = Process.GetProcessesByName("DYSMANTLE");
            foreach (var process in processes) process.Dispose();
            return processes.Length != 0;
        }

        internal static bool HasThirdPartySteamDll(string folder)
        {
            var file = Path.Combine(folder, "steam_api64.dll");
            return File.Exists(file) && String.Equals(FileVersionInfo.GetVersionInfo(file).ProductName,
                "SmokeAPI", StringComparison.OrdinalIgnoreCase);
        }
    }

    internal sealed class ModStore
    {
        private const string PackageResource = "DYSMANTLE.Ukrainian.Payload";
        private const string VoiceMetadataResource = "DYSMANTLE.Ukrainian.VoiceMetadata";
        private const string Manifest = ".ua-dysmantle.sha256";
        private const string PackageId = "DYSMANTLE-Ukrainian-Voice";
        private const string Controller = @"voice-controller\DYSMANTLE-UA-VoiceController.exe";
        private readonly string target;
        private readonly string staging;
        private readonly string previous;

        internal ModStore(string documents)
        {
            if (String.IsNullOrWhiteSpace(documents))
                throw new IOException("Windows не повернула шлях до папки «Документи».");
            target = Path.Combine(documents, "DYSMANTLE Mods", PackageId);
            var transaction = Path.Combine(documents, PackageId + "-Installer");
            staging = Path.Combine(transaction, "staging");
            previous = Path.Combine(transaction, "previous");
        }

        internal static Stream OpenPackage()
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream(PackageResource);
        }

        internal bool IsInstalled { get { return File.Exists(Path.Combine(target, Manifest)); } }
        internal bool IncludesText { get { return File.Exists(Path.Combine(target, @"localizations\uk\language.xml")); } }
        internal bool IncludesVoiceController { get { return File.Exists(Path.Combine(target, Controller)); } }

        internal void StartVoiceController(string gameFolder)
        {
            if (SteamGame.Version(gameFolder) != "1.4.1.8")
                throw new InvalidOperationException("Контролер гучності підтримує DYSMANTLE 1.4.1.8.");
            EnsureNormalParents(target);
            Verify(target);
            var controller = Path.Combine(target, Controller);
            using (Process.Start(new ProcessStartInfo(controller)
            {
                Arguments = "--game \"" + Path.GetFullPath(gameFolder).TrimEnd(Path.DirectorySeparatorChar) + "\" --wait 120",
                UseShellExecute = false,
                CreateNoWindow = true,
                WorkingDirectory = Path.GetDirectoryName(controller)
            })) { }
        }

        internal void Install(string gameFolder)
        {
            Install(gameFolder, true);
        }

        internal void Install(string gameFolder, bool includeText)
        {
            using (var stream = OpenPackage())
            using (var voiceMetadata = includeText ? null : Assembly.GetExecutingAssembly().GetManifestResourceStream(VoiceMetadataResource))
            {
                if (stream == null) throw new InvalidOperationException("У цій збірці відсутній пакет української озвучки.");
                Install(gameFolder, stream, voiceMetadata);
            }
        }

        internal void Install(string gameFolder, Stream stream)
        {
            Install(gameFolder, stream, null);
        }

        private void Install(string gameFolder, Stream stream, Stream voiceMetadata)
        {
            if (SteamGame.Version(gameFolder) != "1.4.1.8")
                throw new InvalidOperationException("Ця збірка мода призначена для DYSMANTLE 1.4.1.8.");
            WithLock(() =>
            {
                if (Directory.Exists(target)) Verify(target);
                EnsureNormalParents(staging);
                Directory.CreateDirectory(staging);
                try
                {
                    Unpack(stream, staging, voiceMetadata);
                    Verify(staging);
                    RequireClosed();
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    if (Directory.Exists(target)) Directory.Move(target, previous);
                    try { Directory.Move(staging, target); }
                    catch
                    {
                        if (Directory.Exists(previous) && !Directory.Exists(target))
                            Directory.Move(previous, target);
                        throw;
                    }
                    if (Directory.Exists(previous)) Directory.Delete(previous, true);
                }
                finally
                {
                    if (Directory.Exists(staging)) Directory.Delete(staging, true);
                }
            });
        }

        internal void Remove()
        {
            WithLock(() =>
            {
                if (!Directory.Exists(target)) return;
                Verify(target);
                RequireClosed();
                Directory.CreateDirectory(Path.GetDirectoryName(previous));
                Directory.Move(target, previous);
                Directory.Delete(previous, true);
            });
        }

        private void WithLock(Action action)
        {
            using (var mutex = new Mutex(false, "Local\\DYSMANTLE-Ukrainian-Voice-Installer"))
            {
                try
                {
                    if (!mutex.WaitOne(0)) throw new IOException("Інша копія інсталятора вже працює.");
                }
                catch (AbandonedMutexException) { }
                try
                {
                    RequireClosed();
                    EnsureNormalParents(target);
                    EnsureNormalParents(staging);
                    EnsureNormalParents(previous);
                    if (Directory.Exists(previous))
                        throw new IOException("Виявлено незавершену попередню операцію. Збережена копія: " + previous);
                    if (Directory.Exists(staging))
                        throw new IOException("Виявлено залишок незавершеного встановлення: " + staging);
                    action();
                }
                finally { mutex.ReleaseMutex(); }
            }
        }

        private static void RequireClosed()
        {
            if (SteamGame.IsRunning()) throw new IOException("Спочатку закрий DYSMANTLE.");
        }

        private static void EnsureNormalParents(string path)
        {
            for (var directory = new DirectoryInfo(path); directory != null; directory = directory.Parent)
            {
                if (directory.Exists && (directory.Attributes & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Каталог є посиланням або перенаправленням: " + directory.FullName);
            }
        }

        private static void Unpack(Stream stream, string destination, Stream voiceMetadata)
        {
            using (var archive = new ZipArchive(stream, ZipArchiveMode.Read, true))
            using (var overrides = voiceMetadata == null ? null : new ZipArchive(voiceMetadata, ZipArchiveMode.Read, true))
            {
                foreach (var file in archive.Entries)
                {
                    if (overrides != null && (file.FullName.StartsWith("localizations/uk/", StringComparison.Ordinal)
                        || file.FullName == "notices/OFL-NotoSans.txt" || overrides.GetEntry(file.FullName) != null))
                        continue;
                    Extract(file, destination);
                }
                if (overrides != null)
                    foreach (var file in overrides.Entries) Extract(file, destination);
            }
        }

        private static void Extract(ZipArchiveEntry file, string destination)
        {
            var path = Resolve(destination, file.FullName);
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (var input = file.Open())
            using (var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write))
                input.CopyTo(output);
        }

        private static string Resolve(string root, string relative)
        {
            var segments = relative.Split('/');
            if (segments.Any(s => String.IsNullOrWhiteSpace(s) || s == "." || s == ".."
                || s.EndsWith(".") || s.EndsWith(" ") || s.IndexOf('\\') >= 0
                || s.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0))
                throw new InvalidDataException("Недопустимий шлях у пакеті.");
            return Path.Combine(root, Path.Combine(segments));
        }

        private static IEnumerable<string> Files(string folder)
        {
            foreach (var item in new DirectoryInfo(folder).EnumerateFileSystemInfos())
            {
                if ((item.Attributes & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Виявлено посилання в каталозі мода: " + item.FullName);
                if ((item.Attributes & FileAttributes.Directory) != 0)
                {
                    foreach (var file in Files(item.FullName)) yield return file;
                }
                else yield return item.FullName;
            }
        }

        private static void Verify(string root)
        {
            var manifest = Path.Combine(root, Manifest);
            if (!File.Exists(manifest))
                throw new IOException("Каталог зайнятий файлами без маніфесту цього інсталятора: " + root);
            var actual = new HashSet<string>(Files(root), StringComparer.OrdinalIgnoreCase);
            actual.Remove(manifest);
            var audioCount = 0;
            var foundInfo = false;
            using (var sha = SHA256.Create())
            {
                foreach (var line in File.ReadLines(manifest, Encoding.UTF8))
                {
                    var columns = line.Split('\t');
                    if (columns.Length != 2 || !Regex.IsMatch(columns[0], "^[a-f0-9]{64}$"))
                        throw new InvalidDataException("Маніфест мода пошкоджений.");
                    if (columns[1] == "mod-info.xml") foundInfo = true;
                    if (columns[1].StartsWith("sfx/", StringComparison.Ordinal)
                        && columns[1].EndsWith(".ogg", StringComparison.Ordinal)) audioCount++;
                    var path = Resolve(root, columns[1]);
                    if (!actual.Remove(path))
                        throw new IOException("Файл відсутній або повторений: " + columns[1]);
                    using (var file = File.OpenRead(path))
                    {
                        var hash = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
                        if (hash != columns[0]) throw new IOException("Файл змінено: " + columns[1]);
                    }
                }
            }
            if (!foundInfo || audioCount == 0) throw new InvalidDataException("У пакеті немає метаданих або аудіо мода.");
            if (actual.Count != 0) throw new IOException("У каталозі мода є додаткові файли. Встановлення чи видалення зупинено.");
        }
    }

    internal sealed class InstallerWindow : Form
    {
        private static readonly Color Canvas = Color.FromArgb(15, 20, 25);
        private static readonly Color Surface = Color.FromArgb(24, 31, 39);
        private static readonly Color Bright = Color.FromArgb(244, 247, 250);
        private static readonly Color Muted = Color.FromArgb(193, 205, 215);
        private static readonly Color Gold = Color.FromArgb(252, 206, 106);
        private static readonly Color Teal = Color.FromArgb(133, 217, 180);
        private readonly ModStore store;
        private readonly TextBox gamePath = new TextBox();
        private readonly Label status = new Label();
        private readonly Label warning = new Label();
        private readonly Label state = new Label();
        private readonly FlowLayoutPanel buttons = new FlowLayoutPanel();
        private readonly Button install = new StyledButton(true);
        private readonly Button remove = new StyledButton(false);
        private readonly CheckBox installText = new CheckBox();
        private readonly bool hasPackage;
        private readonly string logPath;
        private bool busy;

        internal InstallerWindow()
        {
            SuspendLayout();
            store = new ModStore(Environment.GetFolderPath(
                Environment.SpecialFolder.MyDocuments, Environment.SpecialFolderOption.DoNotVerify));
            logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "DYSMANTLE-Ukrainian-Voice", "install.log");
            string version = "";
            int audioCount = 0;
            int textCount = 0;
            bool textDraft = false;
            bool hasLanguage = false;
            using (var payload = ModStore.OpenPackage())
            {
                hasPackage = payload != null;
                if (hasPackage)
                {
                    using (var zip = new ZipArchive(payload, ZipArchiveMode.Read))
                    using (var metadata = zip.GetEntry("mod-info.xml").Open())
                    {
                        hasLanguage = zip.GetEntry("localizations/uk/language.xml") != null;
                        audioCount = zip.Entries.Count(n => n.FullName.StartsWith("sfx/", StringComparison.Ordinal)
                            && n.FullName.EndsWith(".ogg", StringComparison.Ordinal));
                        var info = XDocument.Load(metadata).Descendants("node")
                            .ToDictionary(n => (string)n.Attribute("id"), n => (string)n.Attribute("value"));
                        info.TryGetValue("mod_version", out version);
                        string description;
                        if (info.TryGetValue("description", out description))
                            textDraft = description.IndexOf("Draft Ukrainian text", StringComparison.Ordinal) >= 0;
                        if (hasLanguage)
                        {
                            using (var strings = zip.GetEntry("localizations/uk/language.xml").Open())
                                textCount = XDocument.Load(strings).Descendants("array")
                                    .Where(n => (string)n.Attribute("id") == "STRINGS").Elements("node").Count();
                        }
                    }
                }
            }
            Text = hasLanguage ? "DYSMANTLE — українська локалізація" : "DYSMANTLE — українська озвучка";
            using (var appIcon = Assembly.GetExecutingAssembly().GetManifestResourceStream("DYSMANTLE.Ukrainian.Icon"))
                if (appIcon != null) Icon = new Icon(appIcon);
            Font = new Font("Segoe UI", 11.5F);
            AutoScaleDimensions = new SizeF(96F, 96F);
            AutoScaleMode = AutoScaleMode.Dpi;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(880, hasLanguage ? 625 : 580);
            BackColor = Canvas;
            ForeColor = Bright;

            var scroll = new Panel { Dock = DockStyle.Fill, AutoScroll = true };
            Controls.Add(scroll);
            var layout = new TableLayoutPanel {
                Dock = DockStyle.Top, AutoSize = true, Padding = new Padding(24, 20, 24, 20), ColumnCount = 1
            };
            layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            scroll.Controls.Add(layout);
            var banner = new BannerPanel(hasLanguage) {
                Dock = DockStyle.Top, Height = 162, Margin = new Padding(0, 0, 0, 15)
            };
            layout.Controls.Add(banner);

            var summary = new TableLayoutPanel { Dock = DockStyle.Top, AutoSize = true, ColumnCount = 3, Margin = new Padding(0, 0, 0, 16) };
            for (int i = 0; i < 3; i++) summary.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F / 3F));
            AddSummary(summary, 0, audioCount == 0 ? "—" : audioCount.ToString(), "Голосові кліпи");
            AddSummary(summary, 1, hasLanguage ? textCount.ToString("N0", new System.Globalization.CultureInfo("uk-UA")) : "—",
                hasLanguage ? (textDraft ? "Рядки · редактура триває" : "Українські рядки") : "Текстові рядки");
            AddSummary(summary, 2, String.IsNullOrEmpty(version) ? "—" : version, "Версія пакета");
            layout.Controls.Add(summary);

            var game = new TableLayoutPanel {
                Dock = DockStyle.Top, AutoSize = true, ColumnCount = 1, Padding = new Padding(17, 12, 17, 13),
                Margin = new Padding(0, 0, 0, 13), BackColor = Surface
            };
            game.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            var gameHeader = new TableLayoutPanel { Dock = DockStyle.Top, AutoSize = true, ColumnCount = 2, Margin = new Padding(0, 0, 0, 5) };
            gameHeader.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            gameHeader.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            var gameTitle = MakeLabel("Папка гри Steam", 12F, Bright, FontStyle.Bold);
            gameTitle.Anchor = AnchorStyles.Left;
            state.AutoSize = true;
            state.Anchor = AnchorStyles.Right;
            state.Font = new Font("Segoe UI", 10.5F, FontStyle.Bold);
            state.Margin = new Padding(5, 0, 0, 0);
            gameHeader.Controls.Add(gameTitle, 0, 0);
            gameHeader.Controls.Add(state, 1, 0);
            game.Controls.Add(gameHeader);
            var pathRow = new TableLayoutPanel { Dock = DockStyle.Top, AutoSize = true, ColumnCount = 3, Margin = new Padding(0) };
            pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));
            pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            pathRow.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            var pathBox = new Panel {
                Dock = DockStyle.Fill, Height = 43, BackColor = Color.FromArgb(15, 20, 25),
                Padding = new Padding(11, 10, 11, 0), Margin = new Padding(0, 4, 9, 0)
            };
            gamePath.Dock = DockStyle.Top;
            gamePath.BorderStyle = BorderStyle.None;
            gamePath.BackColor = pathBox.BackColor;
            gamePath.ForeColor = Bright;
            gamePath.Font = new Font("Segoe UI", 11.5F);
            gamePath.AccessibleName = "Папка гри Steam";
            pathBox.Controls.Add(gamePath);
            pathRow.Controls.Add(pathBox, 0, 0);
            pathRow.Controls.Add(NewButton("Автопошук", async (s, e) => await Find()), 1, 0);
            pathRow.Controls.Add(NewButton("Вибрати…", Browse), 2, 0);
            game.Controls.Add(pathRow);

            status.AutoSize = true;
            status.Font = new Font("Segoe UI", 11F);
            status.ForeColor = Bright;
            status.Margin = new Padding(0, 10, 0, 0);
            status.Dock = DockStyle.Top;
            game.Controls.Add(status);
            warning.AutoSize = true;
            warning.Font = new Font("Segoe UI", 10.6F);
            warning.ForeColor = Gold;
            warning.Margin = new Padding(0, 7, 0, 0);
            warning.Dock = DockStyle.Top;
            warning.Visible = false;
            game.Controls.Add(warning);
            game.SizeChanged += (s, e) =>
            {
                status.MaximumSize = warning.MaximumSize = new Size(Math.Max(100, game.ClientSize.Width - 38), 0);
            };
            layout.Controls.Add(game);

            if (hasLanguage)
            {
                installText.Text = "Додати український текст (інтерфейс і субтитри)";
                installText.AutoSize = true;
                installText.Margin = new Padding(3, 0, 0, 7);
                installText.Checked = !store.IsInstalled || store.IncludesText;
                layout.Controls.Add(installText);
            }

            buttons.AutoSize = true;
            buttons.Dock = DockStyle.Top;
            buttons.WrapContents = true;
            buttons.Margin = new Padding(0, 0, 0, 5);
            Configure(install, "Встановити", async (s, e) =>
            {
                bool includeText = installText.Checked;
                string message = includeText ? "Встановлено озвучку й український текст." : "Встановлено лише озвучку.";
                await Run(() => store.Install(gamePathValue, includeText), message);
            });
            Configure(remove, "Видалити", async (s, e) => await Run(store.Remove, "Мод видалено."));
            buttons.Controls.Add(install);
            buttons.Controls.Add(remove);
            buttons.Controls.Add(NewButton("Запустити через Steam", async (s, e) => await LaunchGame()));
            if (!hasLanguage)
                buttons.Controls.Add(NewButton("Субтитри у Workshop", (s, e) => Open(SteamGame.WorkshopUri)));
            buttons.Controls.Add(NewButton("Журнал", (s, e) =>
            {
                var controllerLog = Path.Combine(Path.GetDirectoryName(logPath), "voice-volume.log");
                if (store.IncludesVoiceController && File.Exists(controllerLog)) Open(controllerLog);
                else if (File.Exists(logPath)) Open(logPath);
                else status.Text = "Журнал з’явиться після першої операції.";
            }));
            layout.Controls.Add(buttons);
            if (hasLanguage)
            {
                var help = MakeLabel("", 10.75F, Muted, FontStyle.Regular);
                Action updateHelp = () => help.Text = installText.Checked
                    ? "Вибери запуск із модами в Steam, увімкни мод у меню Mods і вибери мову «Українська»."
                    : "Вибери запуск із модами в Steam і увімкни мод у меню Mods.";
                installText.CheckedChanged += (s, e) => updateHelp();
                updateHelp();
                help.Margin = new Padding(0, 5, 0, 0);
                layout.Controls.Add(help);
            }
            Load += (s, e) => FitInitialWindow(layout, banner, Screen.FromControl(this).WorkingArea);
            Shown += async (s, e) => await Find();
            FormClosing += (s, e) => { if (busy) e.Cancel = true; };
            RefreshButtons();
            ResumeLayout(false);
        }

        private void FitInitialWindow(TableLayoutPanel layout, Control banner, Rectangle workArea)
        {
            var frame = Size - ClientSize;
            var width = Math.Min(Width, workArea.Width);
            var contentWidth = Math.Max(1, width - frame.Width);
            var reserved = status.Height + 2 * warning.Font.Height + status.Margin.Vertical + warning.Margin.Vertical;
            var desiredHeight = layout.GetPreferredSize(new Size(contentWidth, 0)).Height + frame.Height + reserved;
            // Shrink the banner first when a short desktop would otherwise hide the actions.
            if (desiredHeight > workArea.Height)
            {
                var minBanner = (int)Math.Round(banner.Height * 0.55);
                var reduction = Math.Min(desiredHeight - workArea.Height, banner.Height - minBanner);
                banner.Height -= reduction;
                desiredHeight -= reduction;
            }
            var height = Math.Min(Math.Max(desiredHeight, Height), workArea.Height);
            MinimumSize = new Size(Math.Min(710, width), Math.Min(500, height));
            Bounds = new Rectangle(workArea.X + (workArea.Width - width) / 2,
                                   workArea.Y + (workArea.Height - height) / 2, width, height);
        }

        private string gamePathValue;

        private static Label MakeLabel(string text, float size, Color color, FontStyle style)
        {
            return new Label { Text = text, AutoSize = true, Margin = new Padding(0), ForeColor = color,
                Font = new Font("Segoe UI", size, style) };
        }

        private static void AddSummary(TableLayoutPanel parent, int column, string value, string label)
        {
            var tile = new FlowLayoutPanel {
                Dock = DockStyle.Fill, AutoSize = true, FlowDirection = FlowDirection.TopDown, WrapContents = false,
                BackColor = Surface, Padding = new Padding(15, 10, 8, 11), Margin = new Padding(0, 0, column < 2 ? 9 : 0, 0)
            };
            tile.Controls.Add(MakeLabel(value, 18F, Gold, FontStyle.Bold));
            var caption = MakeLabel(label, 10.5F, Muted, FontStyle.Regular);
            caption.Margin = new Padding(1, 1, 0, 0);
            tile.Controls.Add(caption);
            parent.Controls.Add(tile, column, 0);
        }

        private static Button NewButton(string text, EventHandler click)
        {
            var button = new StyledButton(false);
            Configure(button, text, click);
            return button;
        }

        private static void Configure(Button button, string text, EventHandler click)
        {
            button.Text = text;
            button.AutoSize = true;
            button.MinimumSize = new Size(0, 43);
            button.Margin = new Padding(0, 4, 8, 3);
            button.Padding = new Padding(11, 0, 11, 0);
            button.FlatStyle = FlatStyle.Flat;
            button.FlatAppearance.BorderSize = 0;
            button.Font = new Font("Segoe UI", 11F, FontStyle.Bold);
            button.Click += click;
        }

        private async Task Find()
        {
            string path = "";
            await Run(() => path = SteamGame.Find(), null);
            if (!String.IsNullOrEmpty(path)) gamePath.Text = path;
            SetGameStatus();
        }

        private void Browse(object sender, EventArgs args)
        {
            if (busy) return;
            using (var dialog = new FolderBrowserDialog { Description = "Папка DYSMANTLE", ShowNewFolderButton = false })
                if (dialog.ShowDialog(this) == DialogResult.OK) gamePath.Text = dialog.SelectedPath;
            SetGameStatus();
        }

        private void SetGameStatus()
        {
            warning.Visible = false;
            try
            {
                var folder = gamePath.Text.Trim();
                var version = SteamGame.Version(folder);
                status.Text = "Знайдено DYSMANTLE " + version + ".";
                if (SteamGame.HasThirdPartySteamDll(folder))
                {
                    warning.Text = "Стороння Steam DLL. Оверлей і досягнення в цій копії не перевірені.";
                    warning.Visible = true;
                }
            }
            catch (Exception error) { status.Text = error.Message; }
            if (!hasPackage)
            {
                warning.Text = "У цій збірці інсталятора немає пакета озвучки.";
                warning.Visible = true;
            }
            RefreshButtons();
        }

        private async Task Run(Action action, string success)
        {
            if (busy) return;
            gamePathValue = gamePath.Text.Trim();
            busy = true;
            status.Text = "Зачекай…";
            RefreshButtons();
            try
            {
                await Task.Run(action);
                status.Text = success ?? "";
                if (success != null) Record(success);
            }
            catch (Exception error)
            {
                status.Text = error.Message;
                if (success != null) Record(error.Message);
            }
            finally
            {
                busy = false;
                RefreshButtons();
            }
        }

        private void Record(string message)
        {
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(logPath));
                File.AppendAllText(logPath, DateTimeOffset.Now.ToString("o") + " " + message + Environment.NewLine);
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        private void RefreshButtons()
        {
            gamePath.ReadOnly = busy;
            installText.Enabled = !busy;
            buttons.Enabled = !busy;
            install.Enabled = hasPackage && !busy;
            bool installed = store.IsInstalled;
            remove.Enabled = !busy && installed;
            state.Text = !installed ? "Мод не встановлено" : store.IncludesText ? "Озвучка й текст встановлені" : "Встановлено лише озвучку";
            state.ForeColor = installed ? Teal : Muted;
        }

        private void Open(string uri)
        {
            try { Process.Start(new ProcessStartInfo(uri) { UseShellExecute = true }); }
            catch (Exception error) { status.Text = error.Message; }
        }

        private async Task LaunchGame()
        {
            if (!store.IncludesVoiceController)
            {
                Open(SteamGame.LaunchUri);
                return;
            }

            var running = SteamGame.IsRunning();
            await Run(() =>
            {
                store.StartVoiceController(gamePathValue);
                if (!running)
                    using (Process.Start(new ProcessStartInfo(SteamGame.LaunchUri) { UseShellExecute = true })) { }
            }, running ? "Контролер запускається. Повторно відкрий налаштування звуку."
                       : "У Steam вибери «Play DYSMANTLE with Mods».");
        }

        private sealed class BannerPanel : Panel
        {
            private readonly bool hasLanguage;
            private readonly Bitmap artwork;
            private readonly Font heading = new Font("Segoe UI", 30F, FontStyle.Bold);
            private readonly Font subheading = new Font("Segoe UI", 17F, FontStyle.Bold);
            private readonly Font detail = new Font("Segoe UI", 10.5F, FontStyle.Regular);

            internal BannerPanel(bool language)
            {
                hasLanguage = language;
                SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
                using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("DYSMANTLE.Ukrainian.Banner"))
                {
                    if (stream != null)
                    using (var image = Image.FromStream(stream)) artwork = new Bitmap(image);
                }
                AccessibleName = "DYSMANTLE — український мод";
            }

            protected override void OnPaintBackground(PaintEventArgs e)
            {
                var bounds = ClientRectangle;
                if (bounds.Width < 1 || bounds.Height < 1) return;
                e.Graphics.Clear(Surface);
                if (artwork != null)
                {
                    float scale = Math.Max(bounds.Width / (float)artwork.Width, bounds.Height / (float)artwork.Height);
                    int w = (int)Math.Ceiling(artwork.Width * scale), h = (int)Math.Ceiling(artwork.Height * scale);
                    e.Graphics.InterpolationMode = InterpolationMode.HighQualityBicubic;
                    e.Graphics.DrawImage(artwork, new Rectangle(bounds.Width - w, (bounds.Height - h) / 2, w, h));
                }
                using (var fade = new LinearGradientBrush(bounds, Color.FromArgb(254, 15, 20, 25),
                    Color.FromArgb(24, 15, 20, 25), LinearGradientMode.Horizontal))
                {
                    fade.Blend = new Blend {
                        Positions = new[] {0F, .48F, .78F, 1F}, Factors = new[] {0F, .12F, .69F, 1F}
                    };
                    e.Graphics.FillRectangle(fade, bounds);
                }
                float scaleFactor = e.Graphics.DpiY / 96F;
                using (var line = new Pen(Gold, 3F * scaleFactor))
                    e.Graphics.DrawLine(line, 22F * scaleFactor, 33F * scaleFactor, 22F * scaleFactor, bounds.Height - 28F * scaleFactor);
            }

            protected override void OnHandleCreated(EventArgs e)
            {
                base.OnHandleCreated(e);
                using (var g = CreateGraphics())
                    Height = Math.Max(Height, (int)Math.Ceiling(162 * g.DpiY / 96F));
            }

            protected override void OnPaint(PaintEventArgs e)
            {
                base.OnPaint(e);
                var flags = TextFormatFlags.NoPadding | TextFormatFlags.SingleLine | TextFormatFlags.EndEllipsis;
                var g = e.Graphics;
                float scale = g.DpiY / 96F;
                int left = (int)(39 * scale);
                int width = Math.Max(0, Width - left - 12);
                TextRenderer.DrawText(g, "DYSMANTLE", heading, new Rectangle(left, (int)(23 * scale), width, (int)(50 * scale)), Bright, flags);
                TextRenderer.DrawText(g, hasLanguage ? "Українська локалізація" : "Українська озвучка", subheading,
                    new Rectangle(left, (int)(75 * scale), width, (int)(34 * scale)), Gold, flags);
                TextRenderer.DrawText(g, hasLanguage ? "Озвучка, інтерфейс і субтитри" : "Базова гра та три доповнення", detail,
                    new Rectangle(left, (int)(116 * scale), width, (int)(24 * scale)), Bright, flags);
            }

            protected override void Dispose(bool disposing)
            {
                if (disposing)
                {
                    if (artwork != null) artwork.Dispose();
                    heading.Dispose();
                    subheading.Dispose();
                    detail.Dispose();
                }
                base.Dispose(disposing);
            }
        }

        private sealed class StyledButton : Button
        {
            private readonly bool primary;
            private bool hover;
            internal StyledButton(bool accent)
            {
                primary = accent;
                Cursor = Cursors.Hand;
                SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint |
                    ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
            }
            protected override void OnMouseEnter(EventArgs e) { base.OnMouseEnter(e); hover = true; Invalidate(); }
            protected override void OnMouseLeave(EventArgs e) { base.OnMouseLeave(e); hover = false; Invalidate(); }
            protected override void OnPaint(PaintEventArgs e)
            {
                var baseColor = primary ? Gold : Color.FromArgb(39, 50, 62);
                var fill = !Enabled ? Color.FromArgb(38, 45, 54)
                    : hover ? (primary ? Color.FromArgb(255, 222, 150) : Color.FromArgb(52, 65, 78)) : baseColor;
                var fg = primary && Enabled ? Canvas : Enabled ? Bright : Muted;
                var area = new Rectangle(1, 1, Width - 3, Height - 3);
                using (var shape = new GraphicsPath())
                {
                    e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
                    const int arc = 12;
                    shape.AddArc(area.Left, area.Top, arc, arc, 180, 90);
                    shape.AddArc(area.Right - arc, area.Top, arc, arc, 270, 90);
                    shape.AddArc(area.Right - arc, area.Bottom - arc, arc, arc, 0, 90);
                    shape.AddArc(area.Left, area.Bottom - arc, arc, arc, 90, 90);
                    shape.CloseFigure();
                    using (var brush = new SolidBrush(fill))
                        e.Graphics.FillPath(brush, shape);
                    using (var pen = new Pen(Focused ? Teal : primary && Enabled ? Gold : Color.FromArgb(72, 85, 100)))
                        e.Graphics.DrawPath(pen, shape);
                }
                TextRenderer.DrawText(e.Graphics, Text, Font, ClientRectangle, fg,
                    TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine);
            }
        }
    }

    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new InstallerWindow());
        }
    }
}
