extends Node2D
## Cena de teste: a luz dá a volta no personagem e os quadros andam.

@export var ms := 120
@export var sprites: Array[NodePath] = []
var _t := 0.0

func _process(delta: float) -> void:
	_t += delta
	for p in sprites:
		var s := get_node(p) as Sprite2D
		var n := s.hframes
		s.frame_coords.x = int(_t * 1000.0 / ms) % n
	$Luz.position = Vector2(sin(_t * 1.6), -cos(_t * 1.6)) * Vector2(110, 60) + Vector2(0, -10)
