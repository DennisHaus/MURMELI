// MURMELI panel plug-in for Rhino 8 (Windows and macOS).
//
// The plug-in registers a docked panel and the commands Murmeli
// and MurmeliWindow. The panel content is made in Python 3: the
// panel runs python/attach.py next to this .rhp, which builds the
// MURMELI forms (python/murmeli_panel) and puts them into the
// panel. Only PlugIn and Command come from RhinoCommon at compile
// time; Eto and the rest of Rhino are reached by reflection, so
// the plug-in builds without the Rhino SDK (see build_plugin.py).

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.InteropServices;
using Rhino.Commands;
using Rhino.PlugIns;

[assembly: Guid("27d69393-2af2-4a19-820f-cc35ca027ffd")]
[assembly: AssemblyTitle("MURMELIPanel")]
[assembly: AssemblyDescription(
    "MURMELI terrain tools in a Rhino panel, without Grasshopper")]
[assembly: AssemblyCompany("Dennis Häusler")]
[assembly: AssemblyProduct("MURMELI")]
[assembly: AssemblyCopyright("Copyright (c) 2025-2026 " +
                             "Dennis Häusler")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]
[assembly: AssemblyInformationalVersion("1.0.0-beta")]

namespace Murmeli
{
    public class MurmeliPanelPlugIn : PlugIn
    {
        public MurmeliPanelPlugIn()
        {
            Host.Plugin = this;
            Host.OnIdle(() => Host.Register());
        }

        // registered at start-up, so a docked panel comes back
        public override PlugInLoadTime LoadTime
        {
            get { return PlugInLoadTime.AtStartup; }
        }
    }

    [Guid("64e0d52d-3b11-4b49-babe-e25f8318893c")]
    public class MurmeliCommand : Command
    {
        public override string EnglishName
        {
            get { return "Murmeli"; }
        }

        protected override Result RunCommand(Rhino.RhinoDoc doc,
                                             RunMode mode)
        {
            if (!Host.Register())
            {
                Host.Say("MURMELI: no docked panel (" + Host.Error +
                         "), opening a window instead.");
                Host.OnIdle(() => Host.RunPython("window.py"));
                return Result.Success;
            }
            Host.Open();
            return Result.Success;
        }
    }

    [Guid("66cfeb40-45b9-45d5-b60e-029b2b17583f")]
    public class MurmeliWindowCommand : Command
    {
        public override string EnglishName
        {
            get { return "MurmeliWindow"; }
        }

        protected override Result RunCommand(Rhino.RhinoDoc doc,
                                             RunMode mode)
        {
            Host.OnIdle(() => Host.RunPython("window.py"));
            return Result.Success;
        }
    }

    public static class Host
    {
        public const string PanelGuid =
            "ad2b421a-5517-4357-b517-8b41926ed1e7";
        public static object Plugin;
        public static string Error = "";
        static Type panelType;
        static bool registered;
        static readonly List<object> panels = new List<object>();

        static Assembly Rhino
        {
            get { return typeof(PlugIn).Assembly; }
        }

        static Type RhinoType(string name)
        {
            return Rhino.GetType(name, true);
        }

        static Assembly Loaded(string name)
        {
            return AppDomain.CurrentDomain.GetAssemblies()
                .FirstOrDefault(a => a.GetName().Name == name);
        }

        public static string Folder
        {
            get
            {
                return Path.GetDirectoryName(
                    typeof(Host).Assembly.Location);
            }
        }

        public static void Say(string text)
        {
            try
            {
                RhinoType("Rhino.RhinoApp")
                    .GetMethod("WriteLine", new[] { typeof(string) })
                    .Invoke(null, new object[] { text });
            }
            catch (Exception)
            {
            }
        }

        // ------------------------------------------------- idle

        public static void OnIdle(Action action)
        {
            try
            {
                var ev = RhinoType("Rhino.RhinoApp")
                    .GetEvent("Idle");
                EventHandler h = null;
                h = (s, e) =>
                {
                    ev.RemoveEventHandler(null, h);
                    try
                    {
                        action();
                    }
                    catch (Exception ex)
                    {
                        Say("MURMELI: " + ex.Message);
                    }
                };
                ev.AddEventHandler(null, h);
            }
            catch (Exception ex)
            {
                Say("MURMELI: " + ex.Message);
            }
        }

        // ------------------------------------------- the panel

        // Rhino wants a class derived from Eto.Forms.Panel. It is
        // made here at runtime, so the plug-in needs no Eto at
        // compile time: Panel + Guid + a constructor that calls
        // Host.Created(this).
        static Type MakePanelType()
        {
            var eto = Loaded("Eto") ?? Assembly.Load("Eto");
            var basePanel = eto.GetType("Eto.Forms.Panel", true);
            var ab = AssemblyBuilder.DefineDynamicAssembly(
                new AssemblyName("MurmeliPanelHost"),
                AssemblyBuilderAccess.Run);
            var mb = ab.DefineDynamicModule("MurmeliPanelHost");
            var tb = mb.DefineType(
                "Murmeli.MurmeliPanel",
                TypeAttributes.Public | TypeAttributes.Class,
                basePanel);
            tb.SetCustomAttribute(new CustomAttributeBuilder(
                typeof(GuidAttribute).GetConstructor(
                    new[] { typeof(string) }),
                new object[] { PanelGuid }));
            var ctor = tb.DefineConstructor(
                MethodAttributes.Public, CallingConventions.Standard,
                Type.EmptyTypes);
            var il = ctor.GetILGenerator();
            il.Emit(OpCodes.Ldarg_0);
            il.Emit(OpCodes.Call,
                    basePanel.GetConstructor(Type.EmptyTypes));
            il.Emit(OpCodes.Ldarg_0);
            il.Emit(OpCodes.Call,
                    typeof(Host).GetMethod("Created"));
            il.Emit(OpCodes.Ret);
            return tb.CreateTypeInfo().AsType();
        }

        static MethodInfo PanelsMethod(string name, int nargs)
        {
            return RhinoType("Rhino.UI.Panels").GetMethods()
                .FirstOrDefault(m => m.Name == name &&
                                m.GetParameters().Length == nargs);
        }

        public static bool Register()
        {
            if (registered)
                return true;
            try
            {
                panelType = MakePanelType();
                var panels_ = RhinoType("Rhino.UI.Panels");
                var asm = typeof(Host).Assembly;
                var res = asm.GetManifestResourceNames()
                    .FirstOrDefault(n => n.EndsWith(".ico"));
                // (plugin, type, caption, assembly, icon, kind)
                var reg = panels_.GetMethods().FirstOrDefault(m =>
                    m.Name == "RegisterPanel" &&
                    m.GetParameters().Length == 6 &&
                    m.GetParameters()[3].ParameterType ==
                        typeof(Assembly));
                if (reg != null && res != null)
                {
                    var kind = reg.GetParameters()[5].ParameterType;
                    reg.Invoke(null, new object[] {
                        Plugin, panelType, "MURMELI", asm, res,
                        Enum.ToObject(kind, 0) });
                }
                else
                {
                    reg = panels_.GetMethods().First(m =>
                        m.Name == "RegisterPanel" &&
                        m.GetParameters().Length == 4);
                    reg.Invoke(null, new object[] {
                        Plugin, panelType, "MURMELI", null });
                }
                registered = true;
                return true;
            }
            catch (Exception ex)
            {
                var inner = ex.InnerException ?? ex;
                Error = inner.GetType().Name + ": " + inner.Message;
                Say("MURMELI: panel not registered: " + Error);
                return false;
            }
        }

        public static void Open()
        {
            var id = new Guid(PanelGuid);
            try
            {
                var open = RhinoType("Rhino.UI.Panels").GetMethod(
                    "OpenPanel", new[] { typeof(Guid) });
                open.Invoke(null, new object[] { id });
            }
            catch (Exception ex)
            {
                var inner = ex.InnerException ?? ex;
                Say("MURMELI: panel not opened: " + inner.Message);
                OnIdle(() => RunPython("window.py"));
                return;
            }
            if (panels.Any(p => !Attached(p)))
                OnIdle(Attach);
        }

        // called by the panel's constructor
        public static void Created(object panel)
        {
            panels.Add(panel);
            try
            {
                var eto = panel.GetType().BaseType.Assembly;
                var label = Activator.CreateInstance(
                    eto.GetType("Eto.Forms.Label", true));
                label.GetType().GetProperty("Text").SetValue(
                    label, "MURMELI is loading ...");
                panel.GetType().GetProperty("Content").SetValue(
                    panel, label);
            }
            catch (Exception)
            {
            }
            OnIdle(Attach);
        }

        static bool Attached(object panel)
        {
            try
            {
                var tag = panel.GetType().GetProperty("Tag")
                    .GetValue(panel);
                return tag != null && tag.ToString() == "murmeli";
            }
            catch (Exception)
            {
                return false;
            }
        }

        static void Attach()
        {
            if (panels.All(Attached))
                return;
            RunPython("attach.py");
        }

        // ---------------------------------------------- python

        public static void RunPython(string script)
        {
            var dom = AppDomain.CurrentDomain;
            var lib = Path.Combine(Folder, "python");
            dom.SetData("murmeli_pylib", lib);
            dom.SetData("murmeli_panels", panels.ToArray());
            var path = Path.Combine(lib, script);
            if (!File.Exists(path))
            {
                Say("MURMELI: missing " + path);
                return;
            }
            var run = RhinoType("Rhino.RhinoApp").GetMethod(
                "RunScript", new[] { typeof(string), typeof(bool) });
            var macros = new[] {
                "_-RunPythonScript \"" + path + "\"",
                "_-ScriptEditor _Run \"" + path + "\"",
            };
            foreach (var m in macros)
            {
                dom.SetData("murmeli_ran", null);
                run.Invoke(null, new object[] { m, false });
                if (dom.GetData("murmeli_ran") != null)
                    return;
            }
            Say("MURMELI: Python 3 did not run " + path);
        }
    }
}
