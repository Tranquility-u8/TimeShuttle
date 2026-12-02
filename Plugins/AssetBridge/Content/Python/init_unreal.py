"""AssetBridge UE 5.6 startup registration (Editor-only)."""
import unreal


def _register_menu():
    try:
        menus = unreal.ToolMenus.get()
        tools_menu = menus.find_menu("LevelEditor.MainMenu.Tools")
        if not tools_menu:
            return
        section = "AssetBridge"
        tools_menu.add_section(section, "AssetBridge (Blender Game-Ready)")
        entry = unreal.ToolMenuEntry(
            name="AssetBridgeImportBundle",
            type=unreal.MultiBlockType.MENU_ENTRY,
        )
        entry.set_label("AssetBridge: Reimport Last Bundle")
        entry.set_tool_tip("Reimport the most recently synced Blender Game-Ready asset bundle.")
        entry.set_string_command(
            unreal.ToolMenuStringCommandType.PYTHON,
            "",
            "import asset_bridge; asset_bridge.sync_last_bundle()",
        )
        tools_menu.add_menu_entry(section, entry)
        menus.refresh_all_widgets()
    except Exception as exc:
        unreal.log_warning(f"AssetBridge menu registration skipped: {exc}")


_register_menu()
