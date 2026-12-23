shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, specular_disabled;
// Personagem de pixel art num mundo 3D, com mapa de volume e luz em degraus chapados.
// Vai no material_override de um Sprite3D ou AnimatedSprite3D. O recorte do quadro vem do próprio sprite (UV),
// então o mapa troca junto com o quadro, sem animar nada a mais: basta a folha e o mapa terem a mesma grade.
// Godot 4.4 ou mais novo. Num mais antigo, apague a linha do LIGHT_VERTEX: a divisa dos degraus deixa de seguir a grade.

uniform sampler2D folha : source_color, filter_nearest, repeat_disable;
uniform sampler2D mapa : hint_default_white, filter_nearest, repeat_disable;
uniform int degraus : hint_range(0, 12) = 4;
uniform float volume : hint_range(0.0, 2.0) = 1.0;
// 0: o sprite fica como está na cena. 1: gira em pé para a câmera. 2: encara a câmera de frente.
uniform int encara : hint_range(0, 2) = 1;
// Ligue quando usar flip_h no sprite: o desenho vira, e a direção esquerda/direita do mapa vira junto.
uniform bool espelhado = false;

void vertex() {
	if (encara > 0) {
		vec3 frente = INV_VIEW_MATRIX[2].xyz;
		vec3 cima = INV_VIEW_MATRIX[1].xyz;
		if (encara == 1) {
			frente = vec3(frente.x, 0.0, frente.z);
			frente = dot(frente, frente) < 0.0001 ? INV_VIEW_MATRIX[1].xyz : normalize(frente);
			cima = vec3(0.0, 1.0, 0.0);
		}
		vec3 lado = normalize(cross(cima, frente));
		vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
		mat4 m = mat4(vec4(lado * s.x, 0.0), vec4(cima * s.y, 0.0), vec4(frente * s.z, 0.0), MODEL_MATRIX[3]);
		MODELVIEW_MATRIX = VIEW_MATRIX * m;
		MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
	}
}

void fragment() {
	vec4 c = texture(folha, UV);
	ALBEDO = c.rgb;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	vec3 n = texture(mapa, UV).rgb * 2.0 - 1.0;
	if (espelhado) {
		n.x = -n.x;
	}
	n.xy *= volume;
	NORMAL = normalize(TANGENT * n.x + BINORMAL * n.y + NORMAL * max(n.z, 0.05));
	ROUGHNESS = 1.0;
	// A luz é calculada no centro de cada pixel do desenho, não de cada pixel da tela: a divisa do degrau segue a grade.
	vec2 tam = vec2(textureSize(folha, 0));
	mat2 m = mat2(dFdx(UV), dFdy(UV));
	if (abs(determinant(m)) > 1e-12) {
		vec2 a = inverse(m) * ((floor(UV * tam) + 0.5) / tam - UV);
		LIGHT_VERTEX = VERTEX + dFdx(VERTEX) * a.x + dFdy(VERTEX) * a.y;
	}
}

void light() {
	float k = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float longe = ATTENUATION;
	if (degraus > 0) {
		k = floor(k * float(degraus) + 0.5) / float(degraus);
		longe = floor(longe * float(degraus) * 4.0 + 0.5) / (float(degraus) * 4.0);
	}
	k *= longe;
	DIFFUSE_LIGHT += k * LIGHT_COLOR / PI;
}
