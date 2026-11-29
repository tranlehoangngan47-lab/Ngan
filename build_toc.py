from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape

OUT=Path(r'D:\Projects\Ngan\Muc_luc_VN30_Cong_nghe_tai_chinh_Tran_Le_Hoang_Ngan.docx')
pages=[[
'MỤC LỤC',
'Đề tài: Ứng dụng các thuật toán Machine Learning và chỉ báo phân tích kỹ thuật trong dự báo xu hướng tăng, giảm của cổ phiếu thuộc nhóm VN30',
'Sinh viên: Trần Lê Hoàng Ngân | MSSV: 231122033128 | Lớp: 49K33',
'Giảng viên hướng dẫn: TS. Nguyễn Minh Nhật',
'Đơn vị thực tập: Công ty Cổ phần Chứng khoán DSC – Chi nhánh Đà Nẵng',
'Ghi chú: Mục lục đề xuất chưa gán số trang của báo cáo. Số trang được cập nhật sau khi hoàn thiện và dàn trang nội dung.',
'LỜI CẢM ƠN','LỜI CAM ĐOAN','TÓM TẮT BÁO CÁO','DANH MỤC HÌNH ẢNH','DANH MỤC BẢNG BIỂU','DANH MỤC TỪ VIẾT TẮT',
'CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI VÀ ĐƠN VỊ THỰC TẬP',
'1.1. Lý do lựa chọn đề tài',
'1.2. Tổng quan về DSC Chi nhánh Đà Nẵng',
'1.2.1. Quá trình hình thành và phát triển',
'1.2.2. Cơ cấu tổ chức và các hoạt động kinh doanh',
'1.2.3. Vị trí thực tập và các nhiệm vụ được phân công',
'1.2.4. Nhu cầu hỗ trợ phân tích đầu tư tại bộ phận thực tập',
'1.3. Mục tiêu và câu hỏi nghiên cứu',
'1.3.1. Mục tiêu tổng quát và mục tiêu cụ thể',
'1.3.2. Câu hỏi nghiên cứu',
'1.4. Đối tượng và phạm vi nghiên cứu',
'1.4.1. Danh sách 30 mã cổ phiếu và nguyên tắc lựa chọn',
'1.4.2. Dữ liệu ngày trong giai đoạn 01/2020–30/06/2026',
'1.5. Phương pháp nghiên cứu và đóng góp dự kiến',
'1.6. Kết cấu báo cáo', '1.7. Tóm tắt chương'],[
'CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU',
'2.1. Tổng quan về cổ phiếu và nhóm VN30',
'2.1.1. Đặc điểm dữ liệu giá và khối lượng giao dịch',
'2.1.2. Chỉ số VN30 và sự thay đổi cổ phiếu thành phần',
'2.1.3. Xu hướng giá, tỷ suất sinh lợi và kỳ hạn dự báo',
'2.2. Cơ sở lý thuyết về dự báo xu hướng cổ phiếu',
'2.2.1. Giả thuyết thị trường hiệu quả',
'2.2.2. Phân tích kỹ thuật và khả năng dự báo xu hướng',
'2.3. Các chỉ báo phân tích kỹ thuật được sử dụng',
'2.3.1. Chỉ báo xu hướng SMA, EMA và MACD',
'2.3.2. Chỉ báo động lượng RSI và Stochastic Oscillator',
'2.3.3. Chỉ báo biến động Bollinger Bands và ATR',
'2.3.4. Chỉ báo khối lượng OBV và khối lượng trung bình',
'2.4. Các thuật toán Machine Learning đề xuất',
'2.4.1. Bài toán phân loại có giám sát',
'2.4.2. Logistic Regression',
'2.4.3. Support Vector Machine',
'2.4.4. Random Forest',
'2.4.5. XGBoost',
'2.5. Tổng quan các nghiên cứu liên quan',
'2.5.1. Nghiên cứu sử dụng chỉ báo kỹ thuật để dự báo cổ phiếu',
'2.5.2. Nghiên cứu ứng dụng Machine Learning trên thế giới',
'2.5.3. Nghiên cứu trên thị trường chứng khoán Việt Nam',
'2.5.4. Khoảng trống nghiên cứu và hướng tiếp cận của đề tài',
'2.6. Khung nghiên cứu đề xuất',
'2.7. Tóm tắt chương'],[
'CHƯƠNG 3. DỮ LIỆU VÀ PHƯƠNG PHÁP NGHIÊN CỨU',
'3.1. Nguồn dữ liệu và quy trình thu thập',
'3.1.1. Danh sách mã và phạm vi dữ liệu thực tế của từng cổ phiếu',
'3.1.2. Dữ liệu giá, khối lượng và chỉ số thị trường',
'3.1.3. Kiểm tra nguồn, đơn vị và phương pháp điều chỉnh giá',
'3.2. Làm sạch và chuẩn hóa dữ liệu',
'3.2.1. Xử lý dữ liệu thiếu, trùng lặp và bất thường',
'3.2.2. Xử lý ngày nghỉ, thời điểm niêm yết và chuyển sàn',
'3.3. Xây dựng biến mục tiêu và đặc trưng đầu vào',
'3.3.1. Xác định nhãn tăng, giảm và cách xử lý phiên không đổi giá',
'3.3.2. Thời điểm phát hành và kỳ hạn dự báo',
'3.3.3. Đặc trưng giá, tỷ suất sinh lợi và độ trễ',
'3.3.4. Đặc trưng từ các chỉ báo phân tích kỹ thuật',
'3.3.5. Đặc trưng khối lượng, biến động và thị trường',
'3.4. Thiết kế thực nghiệm',
'3.4.1. Lựa chọn mô hình chung hoặc mô hình riêng cho từng mã',
'3.4.2. Chia tập huấn luyện, kiểm định và kiểm tra theo thời gian',
'3.4.3. Kiểm định cuốn chiếu và kiểm soát rò rỉ dữ liệu',
'3.4.4. Chuẩn hóa đặc trưng và xử lý mất cân bằng nhãn',
'3.5. Huấn luyện và lựa chọn mô hình',
'3.5.1. Xây dựng mô hình cơ sở để đối chiếu',
'3.5.2. Huấn luyện các thuật toán và tối ưu siêu tham số',
'3.5.3. So sánh bộ đặc trưng có và không có chỉ báo kỹ thuật',
'3.6. Phương pháp đánh giá và giải thích mô hình',
'3.6.1. Accuracy, Precision, Recall, F1 và Balanced Accuracy',
'3.6.2. Đánh giá xác suất dự báo và lựa chọn ngưỡng phân loại',
'3.6.3. Tầm quan trọng của đặc trưng và phương pháp SHAP',
'3.6.4. Mô phỏng tín hiệu có xét chi phí và điều kiện giao dịch',
'3.7. Công cụ và môi trường thực hiện',
'3.8. Tóm tắt chương'],[
'CHƯƠNG 4. KẾT QUẢ THỰC NGHIỆM VÀ THẢO LUẬN',
'4.1. Thống kê mô tả bộ dữ liệu',
'4.1.1. Quy mô quan sát và mức độ đầy đủ của dữ liệu từng mã',
'4.1.2. Đặc điểm giá, tỷ suất sinh lợi và khối lượng giao dịch',
'4.1.3. Phân bố nhãn tăng, giảm theo mã và thời gian',
'4.2. Phân tích các đặc trưng đầu vào',
'4.2.1. Phân bố và tương quan giữa các đặc trưng',
'4.2.2. Vai trò của các nhóm chỉ báo kỹ thuật',
'4.3. Kết quả dự báo của các mô hình',
'4.3.1. Kết quả trên tập kiểm định và tập kiểm tra',
'4.3.2. So sánh các thuật toán với mô hình cơ sở',
'4.3.3. Giá trị bổ sung của các chỉ báo phân tích kỹ thuật',
'4.4. Phân tích hiệu quả theo từng mã cổ phiếu',
'4.5. Phân tích tính ổn định qua các giai đoạn thị trường',
'4.6. Giải thích mô hình và phân tích trường hợp dự báo cụ thể',
'4.7. Kết quả mô phỏng sử dụng tín hiệu dự báo',
'4.8. Thảo luận kết quả và trả lời câu hỏi nghiên cứu',
'4.9. Hàm ý đối với hoạt động phân tích đầu tư tại DSC',
'4.10. Tóm tắt chương'],[
'CHƯƠNG 5. XÂY DỰNG DASHBOARD VÀ ĐỀ XUẤT ỨNG DỤNG TẠI DSC',
'5.1. Mục tiêu và yêu cầu sử dụng dashboard',
'5.1.1. Người sử dụng và nhu cầu hỗ trợ phân tích',
'5.1.2. Yêu cầu dữ liệu, chức năng và cập nhật kết quả',
'5.2. Thiết kế hệ thống',
'5.2.1. Quy trình thu thập, xử lý dữ liệu và dự báo',
'5.2.2. Lưu trữ dữ liệu và quản lý phiên bản mô hình',
'5.2.3. Thiết kế giao diện dashboard',
'5.3. Các chức năng chính',
'5.3.1. Bảng tổng hợp xu hướng dự báo của 30 mã cổ phiếu',
'5.3.2. Biểu đồ giá, khối lượng và chỉ báo kỹ thuật',
'5.3.3. Xác suất tăng, giảm và thời điểm phát hành dự báo',
'5.3.4. Giải thích dự báo và theo dõi hiệu quả mô hình',
'5.3.5. Lọc mã, tra cứu lịch sử và xuất kết quả',
'5.4. Kiểm thử dữ liệu, chức năng và khả năng cập nhật',
'5.5. Quy trình sử dụng trong công việc tư vấn đầu tư tại DSC',
'5.6. Điều kiện triển khai, giới hạn sử dụng và hướng phát triển',
'5.7. Tóm tắt chương',
'KẾT LUẬN VÀ KIẾN NGHỊ',
'1. Kết quả đạt được so với mục tiêu đề tài',
'2. Hạn chế của nghiên cứu và ứng dụng',
'3. Kiến nghị đối với đơn vị thực tập',
'4. Bài học chuyên môn và kỹ năng từ kỳ thực tập',
'5. Hướng phát triển tiếp theo',
'TÀI LIỆU THAM KHẢO',
'PHỤ LỤC',
'Phụ lục 1. Danh sách 30 mã cổ phiếu và phạm vi dữ liệu',
'Phụ lục 2. Danh mục biến và công thức chỉ báo kỹ thuật',
'Phụ lục 3. Cấu hình mô hình và kết quả chi tiết theo từng mã',
'Phụ lục 4. Mã nguồn và hướng dẫn tái lập kết quả',
'Phụ lục 5. Giao diện và hướng dẫn sử dụng dashboard']]

revisions={
'1.2.4. Nhu cầu hỗ trợ phân tích đầu tư tại bộ phận thực tập':'1.2.4. Quy trình phân tích đầu tư và nhu cầu ứng dụng công nghệ tại DSC',
'1.5. Phương pháp nghiên cứu và đóng góp dự kiến':'1.5. Phương pháp thực hiện và sản phẩm công nghệ dự kiến',
'CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN NGHIÊN CỨU':'CHƯƠNG 2. CƠ SỞ TÀI CHÍNH VÀ CÔNG NGHỆ CHO BÀI TOÁN DỰ BÁO',
'2.2.1. Giả thuyết thị trường hiệu quả':'2.2.1. Thông tin thị trường và giới hạn dự báo giá cổ phiếu',
'2.5.4. Khoảng trống nghiên cứu và hướng tiếp cận của đề tài':'2.5.4. Bài học từ các nghiên cứu và hướng xây dựng giải pháp tại DSC',
'2.6. Khung nghiên cứu đề xuất':'2.6. Quy trình kết hợp dữ liệu tài chính, Machine Learning và dashboard',
'CHƯƠNG 3. DỮ LIỆU VÀ PHƯƠNG PHÁP NGHIÊN CỨU':'CHƯƠNG 3. XÂY DỰNG QUY TRÌNH DỮ LIỆU VÀ MÔ HÌNH DỰ BÁO',
'3.1. Nguồn dữ liệu và quy trình thu thập':'3.1. Thiết kế quy trình thu thập dữ liệu chứng khoán',
'3.1.2. Dữ liệu giá, khối lượng và chỉ số thị trường':'3.1.2. Thu thập dữ liệu giá, khối lượng và chỉ số thị trường bằng Python',
'3.2. Làm sạch và chuẩn hóa dữ liệu':'3.2. Thiết kế cấu trúc dữ liệu, làm sạch và chuẩn hóa',
'3.7. Công cụ và môi trường thực hiện':'3.7. Môi trường lập trình, thư viện và khả năng tái lập quy trình',
'4.8. Thảo luận kết quả và trả lời câu hỏi nghiên cứu':'4.8. Phân tích sai số, giới hạn mô hình và trả lời câu hỏi nghiên cứu',
'CHƯƠNG 5. XÂY DỰNG DASHBOARD VÀ ĐỀ XUẤT ỨNG DỤNG TẠI DSC':'CHƯƠNG 5. PHÁT TRIỂN VÀ ĐÁNH GIÁ DASHBOARD HỖ TRỢ PHÂN TÍCH TẠI DSC',
'5.2.1. Quy trình thu thập, xử lý dữ liệu và dự báo':'5.2.1. Kiến trúc kết nối dữ liệu, mô hình và giao diện người dùng',
'5.2.2. Lưu trữ dữ liệu và quản lý phiên bản mô hình':'5.2.2. Thiết kế lưu trữ dữ liệu, kết quả dự báo và phiên bản mô hình',
'5.4. Kiểm thử dữ liệu, chức năng và khả năng cập nhật':'5.4. Kiểm thử dữ liệu, chức năng, tốc độ xử lý và khả năng cập nhật',
'5.5. Quy trình sử dụng trong công việc tư vấn đầu tư tại DSC':'5.5. Tình huống sử dụng và đánh giá giá trị hỗ trợ công việc tại DSC',
'5.6. Điều kiện triển khai, giới hạn sử dụng và hướng phát triển':'5.6. Quyền sử dụng dữ liệu, phân quyền truy cập và giám sát mô hình',
'4. Bài học chuyên môn và kỹ năng từ kỳ thực tập':'4. Bài học về tài chính, lập trình, phân tích dữ liệu và phát triển ứng dụng',
}
pages=[[revisions.get(t,t) for t in page] for page in pages]
pages[0].insert(4,'Chuyên ngành: Công nghệ tài chính')

def para(text, pagebreak=False):
    big=text=='MỤC LỤC'
    bold=big or text.startswith(('CHƯƠNG','KẾT LUẬN','TÀI LIỆU','PHỤ LỤC','LỜI','DANH MỤC','TÓM TẮT'))
    import re
    sub=bool(re.match(r'^\d+\.\d+\.\d+\.',text))
    indent=360 if sub else 0
    pp=f'<w:spacing w:after="75" w:line="260" w:lineRule="auto"/><w:ind w:left="{indent}"/>'
    if big: pp+='<w:jc w:val="center"/>'
    if pagebreak: pp+='<w:pageBreakBefore/>'
    size=30 if big else 24
    return f'<w:p><w:pPr>{pp}</w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/>{"<w:b/>" if bold else ""}<w:sz w:val="{size}"/><w:color w:val="000000"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
body=''.join(para(t,pi>0 and ti==0) for pi,page in enumerate(pages) for ti,t in enumerate(page))
doc=f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1701"/></w:sectPr></w:body></w:document>'
with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    z.writestr('word/document.xml',doc)
print(OUT)
