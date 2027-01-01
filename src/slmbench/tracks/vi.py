"""Vietnamese versions of our own prompts. Tool names, code, IDs and enum values stay in English."""

ANSWER = "Kết thúc bằng đúng một dòng: ANSWER: <số nguyên>"

MATH = {
    "binary_runs": "Có bao nhiêu xâu nhị phân độ dài {0} không chứa {1} chữ số 1 liên tiếp và có số lượng chữ số 1 chia hết cho {2}?",
    "domino": "Có bao nhiêu cách lát kín một bảng {0} x {1} bằng các quân domino 1 x 2? Các quân domino có thể đặt ngang hoặc dọc. "
              "Các cách lát thu được từ nhau bằng phép quay hoặc phép đối xứng được tính là khác nhau.",
    "grid_colorings": "Mỗi ô của một bảng có {0} hàng và {1} cột được tô bằng một trong {2} màu sao cho hai ô có chung cạnh luôn khác màu. "
                      "Có bao nhiêu cách tô? Các cách tô thu được từ nhau bằng phép quay hoặc phép đối xứng được tính là khác nhau.",
    "cylinder_independent": "Một đồ thị có các đỉnh (i, j) với 0 <= i < {0} và 0 <= j < {1}. Đỉnh (i, j) kề với đỉnh ((i+1) mod {0}, j), và kề với "
                            "đỉnh (i, j+1) khi j+1 < {1}. Đồ thị này có bao nhiêu tập độc lập, tính cả tập rỗng?",
    "near_permutations": "Có bao nhiêu hoán vị p của 1, 2, ..., {0} thỏa mãn |p(i) - i| <= {1} với mọi i?",
    "digit_strings": "Có bao nhiêu xâu gồm {0} chữ số thập phân (được phép có chữ số 0 ở đầu) có tổng các chữ số đúng bằng {1}, không có hai chữ số "
                     "liền kề nào bằng nhau, và biểu diễn một số nguyên chia hết cho {2}?",
    "necklaces": "Các vòng gồm {0} hạt được tạo từ {1} màu, trong đó có một màu đỏ. Hai vòng được coi là giống nhau nếu có thể xoay vòng này "
                 "thành vòng kia; hai vòng là ảnh đối xứng của nhau vẫn được coi là khác nhau, trừ khi xoay được thành nhau. "
                 "Có bao nhiêu vòng có đúng {2} hạt đỏ?",
    "lattice_turns": "Một đường đi từ (0,0) đến ({0},{0}) gồm các bước đơn vị sang phải hoặc lên trên. Đường đi không bao giờ đi qua điểm có "
                     "y > x + {1}, và đổi hướng đúng {2} lần. Có bao nhiêu đường đi như vậy?",
    "box_distributions": "Có bao nhiêu cách xếp {0} quả bóng khác nhau vào {1} chiếc hộp khác nhau sao cho mỗi hộp có ít nhất {2} và nhiều nhất {3} quả bóng?",
    "gap_subsets": "Có bao nhiêu tập con của {{1, 2, ..., {0}}}, tính cả tập rỗng, có tổng các phần tử chia hết cho {2} và không chứa hai phần tử "
                   "nào có hiệu thuộc tập {1}?",
}

CODE_PROMPT = ("Hãy viết một hàm Python 3.12 `{signature}`.\n\n{text}\n\nChỉ dùng thư viện chuẩn. Hàm phải vượt qua tất cả các bài kiểm tra ẩn, "
               "trong đó có dữ liệu lớn. Kết thúc bằng lời giải hoàn chỉnh trong một khối ```python.")

CODING = {
    "best_intervals": "`intervals` là danh sách các phần tử [start, end, weight] với start < end và weight > 0. Hãy chọn nhiều nhất `k` đoạn không "
                      "chồng lên nhau và trả về tổng trọng số lớn nhất có thể. Hai đoạn chỉ chạm nhau (đoạn này kết thúc tại điểm đoạn kia bắt đầu) "
                      "không bị coi là chồng lên nhau. Có tối đa 20.000 đoạn, k <= 12.",
    "xor_pairs_below": "Trả về số cặp chỉ số i < j sao cho (a[i] XOR a[j]) < limit. Có tối đa 40.000 giá trị; các giá trị và limit nằm trong khoảng "
                       "từ 0 đến 1.000.000.",
    "coupon_path": "Một đồ thị vô hướng có các đỉnh 0..n-1 và danh sách cạnh `edges` gồm các phần tử [u, v, w] với w >= 0; có thể có nhiều cạnh nối "
                   "cùng một cặp đỉnh. Bạn có `k` phiếu giảm giá. Mỗi phiếu giảm chi phí của một lần đi qua cạnh từ w xuống w // 2, và mỗi lần đi "
                   "qua cạnh chỉ được dùng nhiều nhất một phiếu. Trả về chi phí nhỏ nhất để đi từ s đến t, hoặc -1 nếu không thể đến t. "
                   "n <= 4.001, k <= 3.",
    "evaluate": "Tính giá trị của một biểu thức số nguyên gồm + - * / ^, dấu ngoặc, dấu trừ một ngôi và có thể có khoảng trắng. Độ ưu tiên từ cao "
                "xuống thấp: ^ (kết hợp phải), dấu trừ một ngôi, sau đó * và / (kết hợp trái), cuối cùng + và - (kết hợp trái). Vì vậy -2^2 bằng -4. "
                "Dấu trừ một ngôi có thể đứng sau bất kỳ toán tử nào, ví dụ 2*-3. Phép chia làm tròn về phía 0. Số mũ không bao giờ âm và không có "
                "phép chia cho 0.",
    "largest_rectangle": "`grid` là danh sách các xâu có độ dài bằng nhau gồm '0' và '1'. Trả về diện tích hình chữ nhật lớn nhất có các cạnh song "
                         "song với trục và chỉ chứa '1', hoặc 0 nếu không có. Kích thước tối đa 500 x 500.",
    "distinct_subsequences": "Trả về số xâu khác nhau có độ dài đúng bằng `k` là dãy con (không nhất thiết liên tiếp) của `s`, lấy theo modulo "
                             "1.000.000.007. Với k = 0, xâu rỗng được tính một lần. len(s) <= 2.000, k <= 300.",
    "cache_sim": "Mô phỏng một bộ nhớ đệm LRU có thời hạn. Các thao tác được cho theo thứ tự thời gian không giảm:\n"
                 "- [\"put\", now, key, value, ttl]: lưu giá trị. Giá trị còn hiệu lực khi thời gian < now + ttl. Nếu khóa đã được lưu, kể cả khi đã "
                 "hết hạn, hãy thay thế nó mà không xóa phần tử nào khác. Nếu không, khi bộ nhớ đệm đang chứa `capacity` phần tử, trước hết xóa tất cả "
                 "các phần tử đã hết hạn, và nếu vẫn đầy thì xóa phần tử được dùng cách đây lâu nhất. Các phần tử hết hạn vẫn chiếm chỗ cho đến khi bị "
                 "xóa theo cách này.\n"
                 "- [\"get\", now, key]: cho giá trị nếu khóa đang được lưu và còn hiệu lực, ngược lại cho -1.\n"
                 "Thao tác put và thao tác get thành công đều làm cho khóa trở thành khóa được dùng gần đây nhất. Trả về danh sách kết quả của tất cả "
                 "các thao tác get.",
    "split_min_max": "Chia danh sách `a` gồm các số nguyên không âm thành đúng `k` phần liên tiếp, mỗi phần có ít nhất `length` phần tử, sao cho tổng "
                     "lớn nhất trong các phần là nhỏ nhất có thể. Trả về tổng đó. len(a) <= 3.000, k <= 8 và k * length <= len(a).",
    "close_inversions": "Trả về số cặp chỉ số i < j sao cho j - i <= d và a[i] > 2 * a[j]. Các giá trị có thể âm. Có tối đa 50.000 giá trị.",
    "task_order": "Các công việc được đánh số 0..n-1. Mỗi cặp [a, b] trong `deps` nghĩa là a phải được làm trước b; các cặp có thể lặp lại. Trả về thứ "
                  "tự hợp lệ nhỏ nhất theo thứ tự từ điển dưới dạng danh sách, hoặc [] nếu không tồn tại. n <= 20.000.",
}

POLICY = """Bạn xét duyệt các yêu cầu hoàn chi phí. Hãy dùng các công cụ để quyết định mọi yêu cầu và tuân thủ chính xác quy định sau.

Xử lý các yêu cầu theo thứ tự ngày, sớm nhất trước; nếu cùng ngày thì theo mã yêu cầu tăng dần. Mỗi quyết
định có thể làm thay đổi các quyết định sau. Với mỗi yêu cầu, áp dụng quy tắc đầu tiên phù hợp:

1. Nếu nhân viên đã có từ {strikes} yêu cầu bị từ chối trở lên trong đợt này: "escalate", lý do
   "employee_flagged". Việc chuyển lên cấp trên không tính là từ chối và không làm thay đổi ngân sách nào.
2. Nếu loại (type) của yêu cầu là "credit": "approve", lý do "credit". Cộng số tiền trở lại vào ngân sách còn
   lại của phòng ban.
3. Nếu số tiền lớn hơn {receipt} và không có hóa đơn: "reject", lý do "no_receipt".
4. Nếu trước đó có một yêu cầu loại "expense" của cùng nhân viên, cùng hạng mục và cùng số tiền, đã được phê
   duyệt và có ngày cách ngày của yêu cầu này nhiều nhất {window} ngày: "reject", lý do "duplicate".
5. Nếu số tiền lớn hơn ngân sách còn lại của phòng ban: "reject", lý do "over_budget".
6. Trong các trường hợp còn lại: "approve", lý do "ok". Trừ số tiền khỏi ngân sách còn lại của phòng ban.

Ngân sách ban đầu: {budgets}.

list_claims chỉ cho biết mã và ngày. Dùng get_claim để xem chi tiết. Gửi đúng một quyết định cho mỗi yêu cầu
bằng submit_decisions; quyết định đã gửi không thể thay đổi. Khi đã quyết định mọi yêu cầu, hãy trả lời "DONE"."""
