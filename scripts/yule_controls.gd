extends CanvasLayer

## Compact display control for the standalone Yule Hearth scene.
## The seven-scene navigation belongs to the Mystic Tide collection and is
## intentionally absent here; only the local pixel/smooth toggle remains.

const BUTTON_WIDTH := 48.0
const BAR_HEIGHT := 23.0
const BAR_TOP := 14.0

var _bar: HBoxContainer
var _pixel_button: Button
var _pixel_mode: Node


func _ready() -> void:
	name = "YuleControls"
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_bar = HBoxContainer.new()
	_bar.name = "DisplayControls"
	_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_bar)
	_pixel_button = Button.new()
	_pixel_button.name = "PixelModeButton"
	_pixel_button.custom_minimum_size = Vector2(BUTTON_WIDTH, BAR_HEIGHT)
	_pixel_button.toggle_mode = true
	_pixel_button.focus_mode = Control.FOCUS_NONE
	_pixel_button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_pixel_button.add_theme_font_size_override("font_size", 8)
	_pixel_button.pressed.connect(_on_pixel_button_pressed)
	_bar.add_child(_pixel_button)
	_pixel_mode = get_node_or_null("/root/PixelMode")
	if _pixel_mode:
		if not _pixel_mode.pixel_mode_changed.is_connected(_on_pixel_mode_changed):
			_pixel_mode.pixel_mode_changed.connect(_on_pixel_mode_changed)
	_refresh()
	_layout_bar()
	get_viewport().size_changed.connect(_layout_bar)


func _layout_bar() -> void:
	if not is_instance_valid(_bar):
		return
	var viewport_width := get_viewport().get_visible_rect().size.x
	_bar.position = Vector2(viewport_width - 12.0 - BUTTON_WIDTH, BAR_TOP)
	_bar.size = Vector2(BUTTON_WIDTH, BAR_HEIGHT)


func set_ui_hidden(hidden: bool) -> void:
	if is_instance_valid(_bar):
		_bar.visible = not hidden


func _on_pixel_button_pressed() -> void:
	if _pixel_mode:
		_pixel_mode.toggle_pixel()
	_refresh()


func _on_pixel_mode_changed(_enabled: bool) -> void:
	_refresh()


func _refresh() -> void:
	if _pixel_button == null:
		return
	var enabled := _pixel_mode != null and bool(_pixel_mode.get("pixel_enabled"))
	_pixel_button.disabled = _pixel_mode == null
	_pixel_button.button_pressed = enabled
	_pixel_button.text = "像素 开" if enabled else "像素 关"
	_pixel_button.tooltip_text = "切换到原生分辨率（P）" if enabled else "切换到 640×360 像素渲染（P）"
	var normal := _style(Color("#111d2c"), Color("#3b4b60"))
	var hover := _style(Color("#26344a"), Color("#c6a7c8"))
	var pressed := _style(Color("#493b5c"), Color("#edc4d9"))
	_pixel_button.add_theme_stylebox_override("normal", normal)
	_pixel_button.add_theme_stylebox_override("hover", hover)
	_pixel_button.add_theme_stylebox_override("pressed", pressed)
	_pixel_button.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	_pixel_button.add_theme_stylebox_override("disabled", pressed if enabled else normal)
	_pixel_button.add_theme_color_override("font_color", Color("#b7c5d2"))
	_pixel_button.add_theme_color_override("font_hover_color", Color("#fff0d2"))
	_pixel_button.add_theme_color_override("font_pressed_color", Color("#fff0d2"))
	_pixel_button.add_theme_color_override("font_disabled_color", Color("#fff0d2") if enabled else Color("#657588"))


func _style(background: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = background
	style.border_color = border
	style.set_border_width_all(1)
	style.set_content_margin_all(2)
	return style
