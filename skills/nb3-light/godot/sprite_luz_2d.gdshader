shader_type canvas_item;
// Luz em degraus chapados para um Sprite2D ou AnimatedSprite2D com CanvasTexture (desenho + mapa de volume).
// Opcional: sem este shader a luz 2D do Godot também usa o mapa, só que em degradê.

uniform int degraus : hint_range(1, 12) = 4;

// A luz é calculada no centro de cada pixel do desenho, não de cada pixel da tela: a divisa do degrau segue a grade.
void fragment() {
	vec2 tam = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 falta = (floor(UV * tam) + 0.5) / tam - UV;
	mat2 m = mat2(dFdx(UV), dFdy(UV));
	if (abs(determinant(m)) > 1e-12) {
		vec2 a = inverse(m) * falta;
		LIGHT_VERTEX.xy += dFdx(VERTEX) * a.x + dFdy(VERTEX) * a.y;
	}
}

void light() {
	float k = max(0.0, dot(NORMAL, LIGHT_DIRECTION));
	k = floor(k * float(degraus) + 0.5) / float(degraus);
	LIGHT = vec4(LIGHT_COLOR.rgb * COLOR.rgb * LIGHT_ENERGY * k, LIGHT_COLOR.a);
}
