extends Node3D
## Cena de teste: a luz dá a volta no personagem e os quadros andam.

@export var ms := 120
@export var sprites: Array[NodePath] = []
var _t := 0.0

func _process(delta: float) -> void:
	_t += delta
	for p in sprites:
		var s := get_node(p) as Sprite3D
		s.frame_coords.x = int(_t * 1000.0 / ms) % s.hframes
	$Luz.position = Vector3(sin(_t * 1.6) * 2.2, 1.3 + cos(_t * 0.7) * 0.6, cos(_t * 1.6) * 1.2 + 0.9)
