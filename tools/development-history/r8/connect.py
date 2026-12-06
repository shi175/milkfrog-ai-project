from pathlib import Path
p=Path(__file__).parent/'project/scripts'
f=p/'UI.gd';s=f.read_text(encoding='utf-8-sig');start=s.index('func _build_menu():');end=s.index('func stat_panel(',start);s=s[:start]+'''func _build_menu() -> void:
 var folio := preload("res://scripts/FolioMenu.gd").new()
 menu_root = folio
 add_child(folio)
 folio.chapter_pressed.connect(get_parent().select_mode)
 cards = folio.cards

'''+s[end:];start=s.index('func show_menu(');end=s.index('func show_hud',start);s=s[:start]+'''func show_menu(_best_text: String) -> void:
 _set_only(menu_root)
 menu_root.refresh(get_parent())

'''+s[end:];s=''.join(line for line in s.splitlines(True) if not line.startswith(('var details=','var badges=','const IDS=','const TITLES=','const TINT=','const TAGS=','var menu_best:')));f.write_text(s,encoding='utf8')
f=p/'Main.gd';s=f.read_text(encoding='utf-8-sig');assert '  State.MENU:\n   if k == KEY_SPACE or k == KEY_ENTER:\n    _on_start()\n' in s;s=s.replace('  State.MENU:\n   if k == KEY_SPACE or k == KEY_ENTER:\n    _on_start()\n','');f.write_text(s,encoding='utf8')
