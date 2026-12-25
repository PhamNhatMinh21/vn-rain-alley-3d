# Góc Hẻm Nhỏ Việt Nam Sau Cơn Mưa Chiều — Blender Cycles + Unreal Engine 5

Dự án không gian 3D tương tác chân thực lấy cảm hứng từ một con hẻm nhỏ Việt Nam lúc chiều muộn, trời vẫn còn mưa lác đác, vũng nước mặt đường phản chiếu biển hiệu quán cà phê vỉa hè và ánh đèn đường vàng ấm.

Được thiết kế và tối ưu riêng cho laptop **CPU Intel Core i5-13500H (Intel Iris Xe 80 EU) + 16 GB RAM**.

## Cấu trúc thư mục
- `DESIGN.md` — Thiết kế không gian, tọa độ, ánh sáng & ngân sách phần cứng Intel Iris Xe.
- `blender/` — Toàn bộ mã nguồn Python (`bpy`) dựng hình, vật liệu PBR, ánh sáng Cycles & bake/xuất FBX:
  - `fetch_assets.py` — Tải 12 bộ PBR 2K + HDRI bầu trời âm u CC0 từ Poly Haven, tạo biển hiệu Việt Nam 2K, mặt nạ vũng nước, bản đồ gợn sóng mưa & âm thanh mưa 3D.
  - `materials.py`, `geom_utils.py`, `mod_ground.py`, `mod_buildings.py`, `mod_props_and_utilities.py`, `assemble.py` — Các module dựng cảnh hoàn chỉnh.
  - `vn_rain_alley.blend` — File Blender gốc đầy đủ có thể mở xem/chỉnh sửa trực tiếp.
  - `bake_and_export.py` — Nướng ánh sáng Cycles GI (`UVMap_Light`) và xuất FBX + collision `UCX_` + `scene_manifest.json` sang UE5.
- `renders/` — Ảnh render Cycles độ phân giải HD (1280×720) kiểm chứng chất lượng ánh sáng, vật liệu và mưa lất phất.
- `ue5_project/` — **Project Unreal Engine 5.4+ hoàn chỉnh** sẵn sàng mở trên Windows:
  - `VNRainAlley.uproject`
  - `Config/` — Cấu hình sẵn DX11, tắt Lumen/Nanite/VSM, Texture Pool 1500 MB, Tonemapper Sharpen, ACES Filmic Auto-Exposure.
  - `Scripts/build_ue5_scene.py` — Script 1-click chạy trong UE5 Editor để tự động dựng trọn bộ map `/Game/Maps/L_VNRainAlley` kèm vật liệu PBR + Cycles GI + vũng nước có gợn mưa rơi + mưa lất phất rơi thời gian thực + âm thanh mưa 3D + tương tác.
  - `Content/RawAssets/` — Toàn bộ FBX, PBR 2K, Baked GI, HDRI, WAV đã đóng gói sẵn.
  - `README_UE5.md` — Hướng dẫn từng bước mở & chơi trong 3 phút.

## Bắt đầu nhanh
Xem hướng dẫn chi tiết tại [`ue5_project/README_UE5.md`](ue5_project/README_UE5.md).
