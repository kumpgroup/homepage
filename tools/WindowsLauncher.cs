using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("KUMP Website")]
[assembly: AssemblyProduct("KUMP Website")]
[assembly: AssemblyDescription("Offline website of the Magnonic and Photonic Devices Research Group")]

internal static class WindowsLauncher
{
    [STAThread]
    private static int Main(string[] args)
    {
        bool prepareOnly = args.Length == 1 && args[0] == "--prepare-only";
        try
        {
            if (args.Length != 0 && !prepareOnly)
                throw new ArgumentException("Use KUMP-Website.exe or KUMP-Website.exe --prepare-only.");

            string homePage = PrepareSite();
            if (prepareOnly)
                Console.WriteLine(homePage);
            else
                Process.Start(new ProcessStartInfo(homePage) { UseShellExecute = true });
            return 0;
        }
        catch (Exception error)
        {
            if (args.Length != 0)
                Console.Error.WriteLine(error.Message);
            else
                MessageBox.Show(error.Message, "KUMP Website", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    private static string PrepareSite()
    {
        using (Stream stream = typeof(WindowsLauncher).Assembly.GetManifestResourceStream("KumpSite.zip"))
        using (SHA256 sha = SHA256.Create())
        {
            string version = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
            stream.Position = 0;
            string root = Path.Combine(Path.GetTempPath(), "KUMP-Website");
            string destination = Path.Combine(root, version);
            Directory.CreateDirectory(root);

            using (ZipArchive site = new ZipArchive(stream, ZipArchiveMode.Read))
            using (Mutex gate = new Mutex(false, @"Local\KUMP-Website-" + version))
            {
                try { gate.WaitOne(); }
                catch (AbandonedMutexException) { /* The interrupted launch released the lock. */ }
                try
                {
                    if (!IsComplete(site, destination))
                        InstallSite(site, root, destination);
                }
                finally { gate.ReleaseMutex(); }
            }
            return Path.Combine(destination, "index.html");
        }
    }

    private static bool IsComplete(ZipArchive site, string directory)
    {
        foreach (ZipArchiveEntry entry in site.Entries)
        {
            FileInfo file = new FileInfo(Path.Combine(directory, entry.FullName));
            if (!file.Exists || file.Length != entry.Length)
                return false;
        }
        return true;
    }

    private static void InstallSite(ZipArchive site, string root, string destination)
    {
        string staging = Path.Combine(root, "extract-" + Guid.NewGuid().ToString("N"));
        try
        {
            site.ExtractToDirectory(staging);
            // Preserve any files left in an incomplete cache, e.g. after disk cleanup.
            if (Directory.Exists(destination))
                Directory.Move(destination, Path.Combine(root, "incomplete-" + Guid.NewGuid().ToString("N")));
            Directory.Move(staging, destination);
        }
        finally
        {
            if (Directory.Exists(staging))
                Directory.Delete(staging, true);
        }
    }
}
