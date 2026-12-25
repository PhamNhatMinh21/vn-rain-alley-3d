# Hướng Dẫn Mở & Chơi Project Trong Unreal Engine 5 (Tối Ưu Intel i5-13500H Iris Xe + 16 GB RAM)

Project **Góc Hẻm Nhỏ Việt Nam Sau Cơn Mưa Chiều** đã được tối ưu sẵn để chạy **mượt & sắc nét** ngay trên laptop **CPU i5-13500H (Intel Iris Xe 80 EU) + 16 GB RAM** mà không cần card rời:
- Đã cấu hình sẵn **DirectX 11 (`DefaultGraphicsRHI_DX11`)** tránh crash driver Intel.
- Đã **tắt Lumen, Nanite, Virtual Shadow Maps** và giới hạn **Texture Streaming Pool = 1.500 MB** để không tràn 16 GB RAM.
- Sử dụng **PBR 2K thật (Poly Haven CC0) + Ánh sáng GI nướng sẵn từ Blender Cycles (`BakedGI`) + Reflection Captures + ACES Filmic Auto-Exposure + Tonemapper Sharpen** cho độ sắc nét sát bản render Cycles.
- Có sẵn **mưa lất phất rơi thời gian thực** (bằng shader WorldPositionOffset siêu nhẹ) + **gợn sóng nước mưa động trên vũng nước** + **âm thanh mưa rơi 3D trên mái tôn**.

---

## Cách mở & dựng toàn bộ scene trong 3 bước (mất ~1 phút)

### Bước 1: Mở project trong Unreal Engine 5.4+ (5.4 / 5.5 / 5.6)
1. Copy thư mục `ue5_project/` về ổ SSD trên máy Windows của bạn (ví dụ: `D:\Projects\VNRainAlley`).
2. Click đúp vào file **`VNRainAlley.uproject`** (nếu bạn dùng UE 5.5 hoặc 5.6, chọn *More Options → Switch Unreal Engine Version* hoặc bấm **Open a copy / Convert in-place**).
3. Chờ UE5 biên dịch shader lần đầu (~1–2 phút, các lần sau mở rất nhanh).

### Bước 2: Chạy 1 lệnh tự động lắp toàn bộ scene
1. Trên thanh menu UE5, chọn **Tools → Execute Python Script...**
2. Chọn file **`Scripts/build_ue5_scene.py`** bên trong thư mục project.
3. Chờ khoảng 20–40 giây: script sẽ tự động import toàn bộ FBX, gắn đầy đủ hơn 30 vật liệu PBR + Cycles GI + vũng nước phản chiếu có gợn mưa + mưa rơi động + 6 nguồn đèn ấm + SkyLight HDRI chiều âm u + PostProcess Auto-Exposure + âm thanh mưa 3D + PlayerStart và lưu thành map **`/Game/Maps/L_VNRainAlley`**.
4. *(Khuyên làm thêm 1 click — mất 5 giây)*: Chọn **Build → Build Reflection Captures** để các vũng nước trên mặt hẻm phản chiếu sắc nét nhất bảng hiệu `CÀ PHÊ SỮA ĐÁ` và đèn đường vàng.

### Bước 3: Nhấn Play để đi lại & tương tác!
- Bấm **`Alt + P`** (hoặc nút **Play** màu xanh) để đi dạo trong hẻm bằng **`W A S D` + chuột**.
- Muốn có góc nhìn người đi bộ thật có trọng lực và bước chân (thay vì bay tự do của DefaultPawn):
  1. Ở **Content Drawer**, bấm **Add → Add Feature or Content Pack → First Person → Add to Project**.
  2. Vào **World Settings → GameMode Override** chọn **`BP_FirstPersonGameMode`**.
  3. Toàn bộ tường 2 bên hẻm đã gắn sẵn va chạm **`UCX_`** nên bạn có thể đi bộ vào hiên quán cà phê mà không xuyên tường!

---

## Thêm nhanh tương tác Phím `E` (Mở cửa cuối hẻm & Bật/tắt đèn quán cà phê)
Trong scene đã tách riêng sẵn các actor gắn Tag chuẩn:
- **`Interactive_EndDoor`** (Tag: `InteractiveDoor`, tâm xoay đặt chính xác ở bản lề trái, `Mobility = Movable`).
- **`SM_Interactive_CafeLightbox`** (Tag: `InteractiveCafeSign`) và 2 đèn Tag **`LightGroup_cafe`**.
- **`L_TapHoa_Porch`** (Tag: `LightGroup_taphoa`).

Để mở cửa cuối hẻm bằng phím **`E`** trong Level Blueprint (chỉ cần 4 node, làm mất 30 giây):
1. Mở **Open Level Blueprint** (icon sơ đồ trên thanh toolbar).
2. Kéo actor `Interactive_EndDoor` từ Outliner vào Level Blueprint.
3. Thêm node **Keyboard `E`** → nối vào **Flip Flop**:
   - Chân `A` → **SetActorRotation** (`New Rotation Z = 90.0`) cho `Interactive_EndDoor` (hoặc nối qua **Timeline** 0→90° trong 0.8s để cửa mở từ từ cực mượt!).
   - Chân `B` → **SetActorRotation** (`New Rotation Z = 0.0`).
4. Tương tự, thêm phím **`L`** nối vào **Toggle Visibility** cho `L_CafeInterior` và `L_CafeSign_Glow` để bật/tắt đèn quán cà phê!

---

## Mẹo tinh chỉnh FPS trên Intel Iris Xe 80 EU
- Nhấn phím **`~`** (tilde) trong game rồi gõ `stat fps` để xem FPS thực tế.
- Nếu muốn sắc nét tối đa hơn nữa (màn 1080p): gõ `r.ScreenPercentage 100` và `r.Tonemapper.Sharpen 0.8`.
- Nếu muốn đạt 60 FPS ổn định tuyệt đối: giữ mặc định `r.ScreenPercentage 85` (đã cấu hình sẵn trong `Config/DefaultScalability.ini`).
