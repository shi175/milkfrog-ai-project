extends SceneTree
## Tests all 6 chapters with real mouse & keyboard events. --qa keeps test results out of user saves.
var game
var menu
var failures := 0

func _initialize():
    call_deferred("run")

func check(ok: bool, title: String):
    print("PASS " if ok else "FAIL ", title)
    if not ok:
        failures += 1

func key(code: Key):
    for down in [true, false]:
        var event := InputEventKey.new()
        event.keycode = code
        event.pressed = down
        root.push_input(event, true)

func click(button: Button):
    var pos := button.get_global_rect().get_center()
    var move := InputEventMouseMotion.new()
    move.position = pos
    move.global_position = pos
    root.push_input(move, true)
    for down in [true, false]:
        var event := InputEventMouseButton.new()
        event.position = pos
        event.global_position = pos
        event.button_index = MOUSE_BUTTON_LEFT
        event.pressed = down
        root.push_input(event, true)

func run():
    game = load("res://main.tscn").instantiate()
    root.add_child(game)
    menu = game.ui.menu_root
    for index in [5, 4, 3, 2, 1, 0]:
        var id: String = menu.IDS[index]
        game.records.clear()
        game.ui.show_menu("")
        await process_frame
        check(not menu.cards[id].disabled and menu.statuses[index].text == menu.TAGS[index], "empty save lists " + id)
        click(menu.cards[id])
        check(game.state == game.State.PLAY and game.mode_id == id, "real mouse enters " + id)
        key(KEY_ESCAPE)
        check(game.state == game.State.PAUSE, "pause " + id)
        game.ui.menu_pressed.emit()
    game.records.set_value("modes/send", "finished", false)
    game.records.set_value("modes/send", "legacy_time", 36.5)
    game.records.set_value("modes/catch", "best_score", 320)
    game.ui.show_menu("")
    check(menu.best.text.contains("36.5"), "legacy time shown")
    key(KEY_UP)
    check(menu.selected == 5 and menu.best.text.contains("320 分"), "wrap up and load score on incomplete save")
    key(KEY_ENTER)
    check(game.mode_id == "catch" and game.state == game.State.PLAY, "keyboard directly starts sixth chapter")
    game._on_menu()
    game.select_mode("missing")
    check(game.state == game.State.MENU, "unknown id ignored")
    game.queue_free()
    await process_frame
    await process_frame
    print("FREE PLAY FAILURES ", failures)
    quit(1 if failures else 0)
