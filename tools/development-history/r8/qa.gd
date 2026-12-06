extends SceneTree
var failures := 0
var game
var page
func _initialize(): call_deferred("run")
func check(value, caption):
    print("OK " if value else "FAIL ", caption)
    if not value: failures += 1
func key(k):
    for down in [true, false]:
        var e := InputEventKey.new(); e.keycode = k; e.pressed = down; root.push_input(e, true)
func click(btn):
    var pos = btn.get_global_rect().get_center()
    var motion := InputEventMouseMotion.new(); motion.position = pos; motion.global_position = pos; root.push_input(motion, true)
    for down in [true, false]:
        var e := InputEventMouseButton.new(); e.position = pos; e.global_position = pos; e.button_index = MOUSE_BUTTON_LEFT; e.pressed = down; root.push_input(e, true)
func run():
    game = load('res://main.tscn').instantiate(); root.add_child(game); page=game.ui.menu_root
    game.records.clear(); game.ui.show_menu(''); await process_frame
    check(page.cards.size()==4 and not page.cards.send.disabled and page.cards.race.disabled and page.cards.night.disabled and page.cards.launch.disabled,'initial chapter and three locks')
    check(page.best.text.contains('—'),'fresh record')
    click(page.cards.race); check(game.state==game.State.MENU,'locked row rejects mouse')
    key(KEY_DOWN); check(page.selected==0,'keyboard skips locked rows')
    key(KEY_ENTER); check(game.state==game.State.PLAY and game.mode_id=='send','Enter starts first chapter')
    key(KEY_ESCAPE); check(game.state==game.State.PAUSE,'Escape pauses gameplay')
    game.ui.menu_pressed.emit(); check(page.visible and game.state==game.State.MENU,'pause returns to folio')
    game.records.set_value('modes/send','legacy_time',25.1); game.ui.show_menu(''); check(page.best.text.contains('旧版 25.1 秒'),'legacy record')
    game.records.set_value('modes/send','finished',true);game.records.set_value('modes/send','best_time',36.2);game.records.set_value('modes/race','best_time',42.5);game.ui.show_menu(''); check(page.best.text.contains('36.2 秒'),'time record takes priority')
    key(KEY_DOWN);check(page.selected==1 and page.best.text.contains('42.5 秒'),'arrows select unlocked row and record')
    key(KEY_ENTER);check(game.mode_id=='race' and game.state==game.State.PLAY,'selected chapter launches from keyboard')
    game._end_round(false); game.ui.menu_pressed.emit();check(page.selected==1 and page.visible,'result returns to same chapter')
    game.records.set_value('modes/race','finished',false);game.records.set_value('modes/night','finished',true);game.records.set_value('modes/launch','best_score',75);game.ui.show_menu('');key(KEY_TAB);check(page.selected==3 and page.best.text.contains('75 分'),'Tab skips locked rows and reads score')
    click(page.cards.send);check(game.mode_id=='send' and game.state==game.State.PLAY,'mouse click launches its actual chapter')
    game._on_menu()
    for dimensions in [Vector2(1280,720),Vector2(900,720),Vector2(2560,1080)]:
        page.size=dimensions;page._fit();check(Rect2(Vector2.ZERO,dimensions).encloses(page.cards.launch.get_global_rect()),'rows fit '+str(dimensions))
    game.queue_free();await process_frame;await process_frame;quit(1 if failures else 0)
