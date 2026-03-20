from astrbot.api import star
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.core.computer.computer_client import session_booter
import copy

def _debraket(val: str)->str:
    return val[1:-1] if len(val) >= 2 and val.startswith('[') and val.endswith(']') else val

@star.register("sandbox_editor", "copilot", "Sandbox Configurator plugin for bwrap and others", "1.0.0")
class SandboxEditor(star.Star):
    def __init__(self, context: star.Context):
        super().__init__(context)
        self.context = context

#    async def get_sandbox_cfg(self, event: AstrMessageEvent):
#        mgr = self.context.astrbot_config_mgr
#        umo = event.unified_msg_origin
#        conf_info = mgr.get_conf_info(umo)
#        
#        if conf_info["id"] == "default":
#            new_cfg_data = copy.deepcopy(mgr.default_conf)
#            conf_id = mgr.create_conf(config=new_cfg_data, name=f"sandbox_{umo}")
#            await mgr.ucr.update_route(umo, conf_id)
#            
#        config = mgr.get_conf(umo)
#        provider_settings = config.get("provider_settings", {})
#        if "provider_settings" not in config:
#            config["provider_settings"] = provider_settings
#        sandbox_cfg = provider_settings.get("sandbox", {})
#        if "sandbox" not in provider_settings:
#            provider_settings["sandbox"] = sandbox_cfg
#        return sandbox_cfg, config

    def refresh_sandbox(self, session_id: str):
        if session_id in session_booter:
            session_booter.pop(session_id, None)

    @filter.command_group("sandbox")
    def sandbox(self):
        """Sandbox Configuration"""
        pass

    @sandbox.command("help")
    async def sandbox_help(self, event: AstrMessageEvent):
        """Show configurable variables for the current backend."""
        cfg = self.context.get_config(umo=event.unified_msg_origin)
        runtime = cfg['provider_settings']['computer_use_runtime']
        msg = """Command `/sandbox` Usage:
`/sandbox help`\t\t\t\t\t\t\tShow this help message
`/sandbox echo [var]`\t\t\t\t\techo value of configurable variable [var]
`/sandbox set [var] [val]`\t\t\tSet value of configurable variable [var] as value [val]
`/sandbox extend [var] [val]`\tExtend value of configurable LIST [var] by value [val]
`/sandbox drop [var] [val]`\t\tDrop value [val] from configurable LIST [var]
"""
        if runtime != 'sandbox':
            msg += f"You are not using a sandbox. Your computer runtime is: {runtime}"
            yield event.plain_result(msg)
            return
        booter = cfg['provider_settings']['sandbox']["booter"]
    
        msg += f"Current booter: {booter}\nConfigurable variables:\n"
        # TODO: make here automatically infered from config
        if booter == "bwrap":
            msg += "- `bwrap_rw_binds` (list)\n- `bwrap_ro_binds` (list)"
        else:
            msg += "No specific variables configured for this booter in this plugin yet."
        yield event.plain_result(msg)
        
    @sandbox.command("echo")
    async def sandbox_echo(self, event: AstrMessageEvent, var: str):
        """Show current value of a config variable."""
        cfg = self.context.get_config(umo=event.unified_msg_origin)
        try:
            val = cfg['provider_settings']['sandbox'][var]
            yield event.plain_result(f"`{var}` = `{val}`")
        except KeyError:
            yield event.plain_result(f"variable {var} do not exist!")

    @sandbox.command("set")
    async def sandbox_set(self, event: AstrMessageEvent, var: str, value: str):
        """Set a config variable."""
        cfg = self.context.get_config(umo=event.unified_msg_origin)
        
        # Parse value differently based on known list variables
        try:
            if isinstance(cfg['provider_settings']['sandbox'][var], list):
                cfg['provider_settings']['sandbox'][var] = [
                        x.strip() for x in _debraket(value).split(",") if x.strip()]
            else:
                cfg['provider_settings']['sandbox'][var] = value
        except KeyError:
            yield event.plain_result(f"variable {var} do not exist!")
            return
            
        cfg.save_config()
        self.refresh_sandbox(event.unified_msg_origin)
        yield event.plain_result(
                f"Config updated: {var} => `{
                cfg['provider_settings']['sandbox'][var]
                }`. Sandbox refresh triggered for current session.")

    @sandbox.command("extend")
    async def sandbox_extend(self, event: AstrMessageEvent, var: str, value: str):
        """Append a value to a list configuration variable."""
        cfg = self.context.get_config(umo=event.unified_msg_origin)
        if var not in ["bwrap_rw_binds", "bwrap_ro_binds"]:
            yield event.plain_result(f"{var} is not recognized as a list variable here.")
            return
        
        lst = cfg.get(var, [])
        if not isinstance(lst, list):
            lst = []
            
        if value not in lst:
            lst.append(value)
            cfg[var] = lst
            cfg.save_config()
            self.refresh_sandbox(event.unified_msg_origin)
            yield event.plain_result(f"Value '{value}' added to {var}. Sandbox refresh triggered.")
        else:
            yield event.plain_result(f"Value '{value}' already exists in {var}.")

    @sandbox.command("drop")
    async def sandbox_drop(self, event: AstrMessageEvent, var: str, value: str):
        """Remove a value from a list configuration variable."""
        cfg = self.context.get_config(umo=event.unified_msg_origin)
        if var not in ["bwrap_rw_binds", "bwrap_ro_binds"]:
            yield event.plain_result(f"{var} is not recognized as a list variable here.")
            return
        
        lst = cfg.get(var, [])
        if not isinstance(lst, list):
            lst = []
            
        if value in lst:
            lst.remove(value)
            cfg[var] = lst
            cfg.save_config()
            self.refresh_sandbox(event.unified_msg_origin)
            yield event.plain_result(f"Value '{value}' removed from {var}. Sandbox refresh triggered.")
        else:
            yield event.plain_result(f"Value '{value}' not found in {var}.")
