// Stand-in for the few RhinoCommon types MurmeliPanel.cs is
// compiled against, for building without the RhinoCommon NuGet
// package. Names, signatures and enum values match RhinoCommon 8.
// build_plugin.py sets the public key token of the reference to
// the one of the real RhinoCommon. Everything else the plug-in
// uses from Rhino is called by reflection at runtime.

using System.Reflection;

[assembly: AssemblyVersion("8.0.23304.9001")]

namespace Rhino
{
    public class RhinoDoc
    {
    }
}

namespace Rhino.Commands
{
    public enum Result
    {
        Success = 0,
        Cancel = 1,
        Nothing = 2,
        Failure = 3,
    }

    public enum RunMode
    {
        Interactive = 0,
        Scripted = 1,
    }

    public abstract class Command
    {
        protected Command()
        {
        }

        public abstract string EnglishName { get; }

        protected abstract Result RunCommand(Rhino.RhinoDoc doc,
                                             RunMode mode);
    }
}

namespace Rhino.PlugIns
{
    public enum PlugInLoadTime
    {
        Disabled = 0,
        AtStartup = 1,
        WhenNeeded = 2,
    }

    public abstract class PlugIn
    {
        protected PlugIn()
        {
        }

        public virtual PlugInLoadTime LoadTime
        {
            get { return PlugInLoadTime.WhenNeeded; }
        }
    }
}
