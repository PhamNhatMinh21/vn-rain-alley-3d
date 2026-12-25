# Góc Hẻm Nhỏ Việt Nam Sau Cơn Mưa Chiều — Architecture & Technical Design

## 1. Mục tiêu & Giới hạn phần cứng đích
- **Máy đích**: Intel Core i5-13500H (Intel Iris Xe Graphics 80 EU) + 16 GB RAM.
- **Engine đích**: Unreal Engine 5.4+ (chạy tốt trên 5.4 / 5.5 / 5.6), cấu hình mặc định DirectX 11 (`DefaultGraphicsRHI_DX11`), tắt Lumen/Nanite/Virtual Shadow Maps, sử dụng **Cycles Baked Lighting + High-Res PBR + Box/Sphere Reflection Captures + ACES Filmic Post-Process**.
- **Ngân sách hiệu năng**:
  - Tổng tam giác toàn cảnh: ~80.000 – 150.000 triangles (giữ 60 FPS ổn định trên Iris Xe).
  - Texture Streaming Pool: 1.500 MB (tổng texture trên đĩa ~100–250 MB, không gây tràn RAM 16 GB).
  - Độ phân giải PBR texture: 2048×2048 cho các bề mặt chính (mặt đường ướt, tường vữa tróc/ẩm rêu, mái tôn, biển hiệu quán cà phê), 1024×1024 cho vật dụng phụ.
  - Lightmap / Baked Cycles Texture: Nướng ánh sáng gián tiếp + bóng mềm từ Blender Cycles lên kênh UV2 (`UVMap_Light`) và/hoặc vật liệu tổng hợp cho UE5.

## 2. Tọa độ không gian (Blender: 1 unit = 1 mét, Z-up)
- **Trục dài con hẻm (Y)**: `Y = -2.0 m` đến `Y = 17.0 m` (tổng ~19 m có thể đi bộ tự do, cuối hẻm ngoặt nhẹ sang phải tạo chiều sâu).
- **Trục ngang con hẻm (X)**: `X = -2.1 m` (tường nhà trái) đến `X = +2.1 m` (tường nhà phải) — bề rộng thực tế 4.2 m.
- **Mặt đường (`X = -1.75..+1.75`)**: Bê tông loang vá nhựa ẩm ướt, có độ võng tự nhiên tụ 4 vũng nước lớn phản chiếu biển hiệu đèn, đèn đường và bầu trời chiều sau mưa.
- **Bậc tam cấp & rãnh thoát nước**: Dọc hai bên mép tường (`|X| = 1.75..2.1`), kèm nắp cống gang đúc.
- **Dãy nhà bên trái (`X = -2.1`, mặt hướng +X)**:
  - `Y = 0.0..6.5`: **Quán Cà Phê Vỉa Hè** — tường vàng cũ ố nước mưa, mái tôn nghiêng, biển hiệu hộp đèn `CÀ PHÊ - TRÀ ĐÁ` phát sáng ấm, cửa sắt xếp kéo mở nửa vào gian quán lát gạch bông (tủ kính, quầy gỗ, đèn dây tóc vàng), bàn ghế nhựa thấp + ly cà phê sữa đá, biển số nhà `42/18`.
  - `Y = 6.5..13.5`: **Nhà ống 2 tầng cũ** — tường xanh ngọc phai màu, ban công tầng 2 có chuồng cọp sắt & giàn hoa giấy đỏ hồng rủ xuống, cửa sổ chớp gỗ hé mở ánh đèn ấm, hộp công tơ điện, ống nước PVC, cục nóng điều hòa.
  - `Y = 13.5..17.0`: Tường góc nhà gạch vữa cũ.
- **Dãy nhà bên phải (`X = +2.1`, mặt hướng -X)**:
  - `Y = -1.0..5.5`: Nhà tường vữa xám trắng bong tróc lộ mảng gạch đỏ, cửa sắt xanh, chậu cây kiểng sát chân tường, cục nóng điều hòa tầng 2.
  - `Y = 5.5..12.5`: **Tiệm Tạp Hóa / Sửa Xe cũ** — cửa sắt xếp sơn xanh xám đóng hờ, biển sơn cũ `TẠP HÓA CÔ BA`, đèn hiên vàng ấm, xô nhựa, chậu cây, chổi.
  - `X = +1.72, Y = 7.2`: **Cột điện bê tông ly tâm** — bậc leo sắt gỉ, hộp cáp viễn thông, tờ rơi dán cột, cần đèn đường sodium `2700K` ở độ cao `Z = 5.4 m`.
- **Cuối hẻm (`Y = 16.5`, mặt hướng -Y)**:
  - Mặt tiền nhà góc sơn vàng đất có **cửa gỗ/sắt tương tác mở được**, đèn hiên ấm, chậu cây, mái ngói, lối hẻm rẽ phải tạo chiều sâu sương ẩm.
- **Trên cao (`Z = 4.0..6.2`)**:
  - Mạng lưới bó dây điện & cáp viễn thông võng tự nhiên (catenary curves) + cuộn cáp dự phòng bắc ngang hai bên hẻm.

## 3. Chiến lược ánh sáng & Hậu kỳ (Chuẩn chân thực)
- **Bầu trời chiều sau mưa (Blue Hour Overcast)**: Nhiệt màu mát `7000K`, ánh sáng khuếch tán mềm khiến bóng đổ không bị đen đặc mà ngả xanh lam nhẹ đúng thực tế ảnh chụp ngoài trời âm u.
- **Nguồn sáng ấm tương phản (`2600K–3000K`)**:
  - Đèn hộp biển hiệu quán cà phê (`Y = 3.2, X = -1.65, Z = 2.65`).
  - Đèn dây tóc trong gian quán cà phê (`X = -2.8, Y = 3.2, Z = 2.55`).
  - Đèn đường trên cột điện (`X = +0.6, Y = 7.2, Z = 5.3`).
  - Đèn hiên tiệm tạp hóa (`X = +1.8, Y = 9.0, Z = 2.7`) & đèn hiên nhà cuối hẻm (`X = -0.3, Y = 16.1, Z = 2.7`).
- **Hậu kỳ giống camera thực tế (UE5 PostProcessVolume + Preview)**:
  - ACES Filmic Tone Mapping.
  - Auto Exposure mượt (bước vào hiên quán tối → tự nâng sáng; bước ra giữa hẻm sáng → tự giảm nhẹ).
  - Subtle Bloom cho biển hiệu & đèn ướt, Film Grain rất nhẹ, Sharpen (`r.Tonemapper.Sharpen=0.6`), Vignette nhẹ.

## 4. Tương tác trong UE5
- Di chuyển góc nhìn thứ nhất (`WASD` + chuột, va chạm tường & đồ vật chuẩn `UCX_`).
- Phím `E` tương tác khi nhìn gần:
  - Bật/tắt biển hiệu & đèn hiên quán cà phê.
  - Mở/đóng cánh cửa gỗ cuối hẻm (xoay mượt 90°).
  - Bật/tắt đèn hiên tiệm tạp hóa.
  - Bật/tắt đèn pin cầm tay (`F`).
- Âm thanh nền 3D (tiếng mưa rơi lộp độp trên mái tôn, nước nhỏ giọt vào vũng nước, âm thanh phố xa).
