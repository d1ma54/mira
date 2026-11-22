# 3D-модель компоновки MIRA

Концепция «два ряда карт» (ТЗ 2.2, 2.5, 2.9). Размеры — оценка, детали на картах — по составу AFE, расставлены условно.

- `layout_two_rows.py` — все размеры и детали в одном месте; пишет `mira-two-rows.glb` (для NOVA) и `.json`.
- `make_html.py` — собирает автономную страницу `../concept-3d-two-rows.html`: three.js r128, OrbitControls, GLTFLoader и GLB внутри файла, без внешних загрузок. Так она открывается и в NOVA.

Пересборка (нужны Python, `trimesh`, `numpy`, `scipy` и файлы three.js r128):

```bash
python3 docs/models/layout_two_rows.py docs/models/mira-two-rows
python3 docs/models/make_html.py docs/models/mira-two-rows three.min.js OrbitControls.js GLTFLoader.js docs/concept-3d-two-rows.html
```
