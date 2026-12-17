# Blender 모델 만들기 (Claude)

원화(docs/art)에서 인물을 오려 내고, 실루엣을 부풀린 3D 모델에 원화를 그대로 입혀 `game/assets/models/*.glb`로 내보낸다. 그림체는 바꾸지 않는다.

```
pip install bpy scipy pillow      # Blender 5.3 (무료)
python seg.py / cut.py            # 원화에서 인물 오리기 -> /tmp/cut/fig
python build.py game/assets/models
```
