from pathlib import Path
import json,hashlib,collections,sys
D=Path('output/sgstr_thesis')
R=Path('results/chatbot/revision')
O=Path('results/rq1_rq2/final-official-20261224')
C=Path('chunk/benchmark/data/final_test')
F=Path('results/chatbot/final_acceptance')
A=Path('results/chatbot/experimental-release')
def j(f):return json.loads(f.read_text('utf8'))
def l(f):return list(map(json.loads,f.read_text('utf8').splitlines()))
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def save(f,o):f.write_text(json.dumps(o,indent=2,ensure_ascii=False),'utf8')
work=D/'v2_audit'

from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from docx.shared import Cm,Pt
from copy import deepcopy
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
fig=Figure(figsize=(8,4.15))
ax=fig.add_axes([0,0,1,1]); ax.set(xlim=(0,12),ylim=(0,6));ax.axis('off')
for i,(title,box) in enumerate([
 ('TÀI LIỆU',['PDF và mã băm','Trích xuất, OCR','Phân đoạn','SG-STR và chỉ mục']),
 ('CÂU HỎI',['Tài liệu đã chọn','Chỉ tiêu và kỳ','BM25 và xếp hạng','Chọn bằng chứng']),
 ('PHẢN HỒI',['Kiểm tra dữ kiện','Quy tắc hoặc LLM','Kiểm tra trích dẫn','Câu trả lời và nguồn'])]):
 x=2+i*4
 ax.text(x,5.65,title,ha='center',weight='bold',fontsize=12,color='#13405a')
 for k,t in enumerate(box):
  y=4.94-k*1.02
  ax.add_patch(FancyBboxPatch((x-1.59,y-.32),3.18,.64,boxstyle='round,pad=0.03,rounding_size=0.08',fc=['#eaf3fa','#e6f3eb','#fbf1df'][i],ec='#416379'))
  ax.text(x,y,t,ha='center',va='center',fontsize=11.3)
  if k:ax.annotate('',(x,y+.33),(x,y+.70),arrowprops=dict(arrowstyle='->',color='#18425d',shrinkA=0,shrinkB=0))
for x,y,t in [(3.62,4.94,4.94),(3.62,1.88,2.90),(7.62,1.88,4.94)]:
 ax.plot([x,x+.38,x+.38],[y,y,t],lw=1,color='#18425d')
 ax.annotate('',(x+.76,t),(x+.38,t),arrowprops=dict(arrowstyle='->',color='#18425d',shrinkA=0,shrinkB=0))
ax.text(6,.73,'React hiển thị tài liệu và hội thoại    •    FastAPI điều phối xử lý và lưu phiên',ha='center',size=11.3,color='#13405a')
ax.text(6,.25,'Mã tài liệu, đoạn, trang và vị trí ô kết nối phản hồi với PDF gốc.',ha='center',size=11)
fig.savefig(work/'architecture.png',dpi=280)
src=next(D.glob('*HOP_v1.docx'))
dest=src.with_name(src.name.replace('v1','v2'))
if dest.exists() and '--regenerate' not in sys.argv:raise FileExistsError(dest)
d=Document(src)
p=d.paragraphs
assert len(p)==900 and '5.6' in p[416].text
def edit(i,s):
 runs=p[i].runs
 runs[0].text=s
 if i>220 or i<60:
  for r in runs[1:]:r.text=''
def add(i,s):
 return p[i].insert_paragraph_before(s,style='Normal')
serial=5000
def field(i,index,title,model=460,idx=99):
 global serial
 serial+=1
 node=deepcopy(p[model]._p)
 node.attrib.pop(qn('w14:paraId'),None)
 p[i]._p.addprevious(node)
 q=Paragraph(node,p[i]._parent)
 q.runs[0].text=title
 for run in q.runs[1:]:run.text=''
 name='ThesisV2_'+str(serial)
 for x in node.xpath('.//w:bookmarkStart|.//w:bookmarkEnd'):
  x.set(qn('w:id'),str(serial))
  if x.tag==qn('w:bookmarkStart'):x.set(qn('w:name'),name)
 entry=deepcopy(p[idx]._p)
 entry.attrib.pop(qn('w14:paraId'),None)
 p[index]._p.addprevious(entry)
 Paragraph(entry,p[index]._parent).runs[0].text=title
 entry.xpath('.//w:instrText')[0].text=' PAGEREF '+name+' '+chr(92)+'h '
def pair(a,b,s):edit(a,s);edit(b,s)
def remove(i):p[i]._p.getparent().remove(p[i]._p)
def move(i,k):p[k]._p.addprevious(p[i]._p)
edit(48,'RQ1 đo chất lượng truy hồi đoạn liên quan. RQ2 đo mức đáp ứng các yêu cầu bằng chứng. Hai phép đối chứng dùng chung ràng buộc nguồn đã chú giải cho câu hỏi. Ứng dụng tự phân tích câu hỏi và được kiểm thử riêng.')
edit(49,'Soft bật SG-STR đạt Recall@5 là 63,33% trên 87 câu. Trên 81 câu RQ2, Coverage@5 đạt 51,38% và Sufficiency@5 đạt 48,15% (39 câu so với 32 khi tắt). Trong đợt kiểm thử ứng dụng tháng 12/2026, truy hồi thích ứng tìm đủ nhóm cho 40/81 câu. Demo ON đạt 68/68 trường hợp hồi quy chấm tự động trên hai PDF FPT, không gọi mô hình ngôn ngữ. Khả năng khái quát sang báo cáo mới còn cần kiểm chứng.')
edit(54,'RQ1 measures retrieval of relevant passages and RQ2 measures evidence coverage and sufficiency. Both use fixed, annotated query constraints. The application infers these constraints from user input and is evaluated separately.')
edit(55,'Soft ranking with SG-STR achieved 63.33% Recall@5 on 87 questions. On 81 RQ2 questions, Coverage@5 was 51.38% and Sufficiency@5 was 48.15% (39 questions versus 32 with SG-STR off). In the December 2026 application tests, adaptive retrieval covered 40 of 81 questions. Demo ON passed 68 of 68 automatically scored regression cases on two FPT reports without calling a language model. Generalization to new reports remains unverified.')
edit(234,'Về nghiên cứu, nhóm đo tác động của ánh xạ kỳ khi các ràng buộc nguồn phía câu hỏi đã được xác định. Về triển khai, nhóm xây dựng ứng dụng tự phân tích câu hỏi, tra cứu số liệu và dẫn về trang gốc. Kết quả kiểm thử của từng đợt phản ánh phiên bản và dữ liệu tại mốc đó.')
edit(416,p[416].text.replace('trong phần 5.6','ở Phụ lục B.2.2, Hình B.2,'))
edit(543,p[543].text.replace('ở phần 5.6','ở Phụ lục B.2').replace('ngữ cảnh header','ngữ cảnh tiêu đề'))
add(425,'Trong RQ1 và RQ2, thông tin nguồn đã chú giải phía câu hỏi (Gold Query Provenance) xác định doanh nghiệp, kỳ báo cáo, kỳ của dữ kiện, phạm vi và loại báo cáo khi áp dụng. Danh sách required_fields chỉ định các trường cần so khớp. BM25 chỉ dùng văn bản để tạo tập ứng viên. Hard và Soft cùng nhận các ràng buộc đã chú giải ở cả hai nhánh.')
add(425,'Thông tin nguồn của ứng viên được trích từ tài liệu. Nhánh ON dùng ánh xạ kỳ hiệu lực, còn OFF giữ kỳ đầu vào. Nhãn liên quan của RQ1 và nhóm hỗ trợ của RQ2 chỉ được dùng ở bước chấm. Các trường của câu hỏi không cung cấp giá trị tài chính cần tìm. Thiết kế này tách ảnh hưởng của hiệu chỉnh phía tài liệu khỏi sai số tự động phân tích câu hỏi.')
pair(97,458,'4.5. Xây dựng hệ thống hỏi đáp báo cáo tài chính')
move(460,459)
pair(98,460,'4.5.1. Kiến trúc tổng thể hệ thống')
edit(459,'Hình 4.7 mô tả hai luồng gặp nhau tại bước chọn bằng chứng. Khi tiếp nhận tài liệu, máy chủ xây dựng chỉ mục và lưu vị trí nguồn. Khi người dùng đặt câu hỏi, hệ thống xác định dữ kiện cần tra, tìm đoạn phù hợp trong tài liệu đã chọn và dựng phản hồi. React quản lý tương tác, còn FastAPI điều phối xử lý và trao đổi dữ liệu theo phiên.')
q=add(461,'');q.alignment=1;q.paragraph_format.keep_with_next=True;q.paragraph_format.first_line_indent=Cm(0)
q.add_run().add_picture(str(work/'architecture.png'),width=Cm(15))
field(461,163,'Hình 4.7. Quan hệ giữa xử lý tài liệu, truy hồi và phản hồi',316,157)
add(461,'SG-STR kiểm chứng ánh xạ giá trị–kỳ. Bộ chọn bằng chứng kiểm tra mức đáp ứng yêu cầu của câu hỏi. Bộ kiểm tra phản hồi đối chiếu nội dung sẽ hiển thị với dữ kiện và nguồn trích dẫn. Một ánh xạ kỳ đúng vẫn có thể thuộc chỉ tiêu khác với chỉ tiêu được hỏi.')
move(464,461)
pair(99,464,'4.5.2. Tiếp nhận và xử lý tài liệu')
edit(461,'Máy chủ tính mã băm SHA-256 của PDF để nhận diện nội dung trùng và tra cứu chỉ mục đã có. Với tệp mới, hệ thống trích văn bản theo trang, sử dụng OCR khi cần và phân đoạn văn bản hoặc dòng bảng. Mỗi đoạn giữ định danh tài liệu và trang để có thể đối chiếu với bản gốc.')
edit(462,'Giao diện theo dõi tiến độ xử lý nền. Người dùng có thể đặt câu hỏi khi tài liệu đã sẵn sàng. Việc tái sử dụng chỉ mục giảm công việc lặp lại khi mở lại cùng PDF. Đối với một số bảng chưa nhận diện đủ cấu trúc, ứng dụng còn có thể đọc lại ảnh trang và kiểm tra thứ tự ngày trên tiêu đề.')
move(470,463)
pair(100,470,'4.5.3. Tích hợp phương pháp SG-STR')
edit(463,'Ở bước chuẩn bị chỉ mục, bộ tích hợp đưa dòng bảng vào SG-STR v1.1 và lưu quan hệ giữa cột số và kỳ trước, sau quyết định. Ứng dụng chọn cách nhìn gốc hoặc hiệu lực khi truy vấn cùng tài liệu. Thao tác chuyển chế độ không đòi hỏi chạy lại OCR.')
add(465,'Nếu thiếu căn cứ xác nhận kỳ, SG-STR giữ lại biểu diễn ban đầu. Tệp PDF vẫn có thể chứa những dòng khác đủ căn cứ để trả lời. Việc đọc lại ảnh nhằm tìm một giá trị bị thiếu thuộc tầng trích xuất. Bản thân phép hiệu chỉnh kỳ không tái tạo chữ số.')
def h4(i,n,s):field(i,101,f'4.5.{n}. '+s)
h4(465,4,'Phân tích câu hỏi và truy hồi bằng chứng')
edit(465,'Khác với điều kiện tại Mục 4.3.1, ứng dụng suy ra ràng buộc nguồn từ văn bản người dùng, tài liệu đã chọn và ngữ cảnh hội thoại. Bộ phân tích xác định doanh nghiệp, phạm vi, chỉ tiêu và kỳ. Nếu người dùng so sánh doanh thu thuần và lợi nhuận sau thuế với cùng kỳ, kế hoạch cần bốn cặp chỉ tiêu–kỳ.')
edit(466,'Sau khi lọc tài liệu, BM25 tạo tập ứng viên. Bộ xếp hạng xét mức khớp từ vựng và thông tin nguồn. Khi còn thiếu dữ kiện, bộ chọn có thể mở rộng danh sách, truy vấn riêng chỉ tiêu còn thiếu hoặc tìm dòng cùng bảng. Việc chọn đoạn kết thúc khi đáp ứng yêu cầu hoặc hết phạm vi tìm kiếm. Giá trị cạnh tranh vẫn cần được kiểm tra trước khi tính toán.')
h4(467,5,'Kiểm chứng dữ kiện và tính toán tài chính')
edit(467,'Mỗi giá trị được đối chiếu với chỉ tiêu, doanh nghiệp, phạm vi báo cáo, đơn vị và ngày hoặc khoảng thời gian. Số dư tại ngày chốt khác với dòng tiền trong kỳ. Hai cột cùng mang năm 2026 có thể lần lượt biểu thị quý và lũy kế. Khi thiếu tiêu đề, hệ thống cần xác định được quan hệ giữa cột và dòng trước khi dùng giá trị.')
edit(468,'Bộ tính toán sử dụng Decimal để chuẩn hóa đơn vị và thực hiện phép tính. Chẳng hạn, biên lợi nhuận gộp bằng lợi nhuận gộp chia doanh thu thuần cùng kỳ, nhân 100. Khi mẫu số không dương, hệ thống không công bố tỷ lệ này. Khi tổng và thành phần mâu thuẫn, kiểm tra quan hệ có thể loại giá trị khỏi phép tính nhưng giữ lại vị trí để tra cứu.')
h4(469,6,'Xây dựng và kiểm chứng câu trả lời')
edit(469,'Với câu hỏi có dữ kiện cấu trúc, ứng dụng ưu tiên trình bày các giá trị đã xác minh và kết quả tính kèm nguồn. Khi mới đáp ứng một phần, phản hồi có thể liệt kê các mục còn thiếu hoặc đề nghị người dùng làm rõ. Nếu báo cáo được nhận diện là khác doanh nghiệp, phạm vi hoặc kỳ yêu cầu, hệ thống có thể dừng và yêu cầu chọn lại tài liệu.')
add(471,'Với câu diễn giải, mô hình ngôn ngữ nhận câu hỏi và trích đoạn đã chọn. Bộ kiểm tra đối chiếu các số, chỉ tiêu và tham chiếu trước khi hiển thị. Khi không xác minh được, ứng dụng có thể thông báo giới hạn hoặc chỉ tới tài liệu nguồn. Một đoạn có trích dẫn hợp lệ vẫn có thể trả lời sai ý, như trường hợp tại Mục 5.4.8.')
h4(471,7,'Quản lý hội thoại và truy nguyên nguồn')
edit(471,'Máy chủ lưu nhiệm vụ đang thực hiện theo phiên và tài liệu. Một lượt mới có thể bổ sung số liệu, sửa giá trị hoặc xác nhận kỳ. Khi người dùng nêu số trang, hệ thống coi đây là chỉ dẫn tra cứu. Chỉ sau khi đối chiếu được với dữ kiện phù hợp mới có thể xác nhận nguồn PDF.')
h4(473,8,'Giao diện và chức năng ứng dụng')
edit(473,'Người dùng chọn báo cáo, kiểm tra từng ô trước và sau hiệu chỉnh, gửi câu hỏi và mở trang gốc từ số trích dẫn. Giao diện nhận thông tin truy hồi, trích dẫn và nội dung qua luồng sự kiện. Mã yêu cầu và số phiên bản hội thoại giúp phát hiện việc gửi lặp hoặc cập nhật đồng thời.')
add(474,'Trong kịch bản ở Mục 5.4.4, người đọc có thể đối chiếu hai cột trên cùng một trang. Khi tiếp tục hội thoại, người đọc cần phân biệt chỉ tiêu do mình cung cấp với chỉ tiêu đã truy nguyên được từ PDF. Hình 5.10 và Hình 5.11 minh họa giao diện tại đợt kiểm thử được lưu.')

add(547,'Để so sánh OFF và ON, nhóm cố định tập 100 ứng viên của từng câu, các trường bắt buộc và thông tin nguồn phía câu hỏi như Mục 4.3.1. Nhãn liên quan chỉ xuất hiện ở bước chấm. Vì vậy, chênh lệch phản ánh điều kiện đã biết ràng buộc câu hỏi và không đo khả năng tự nhận diện các ràng buộc ấy trong hội thoại.')
add(565,'Bảy câu chuyển từ thiếu sang đủ ở Soft là Q002, Q009, Q010, Q011, Q012, Q027 và Q028. Các câu dùng chung tài liệu nên không thể xem đây là bảy lần xác nhận độc lập trên các doanh nghiệp khác nhau.')
pair(113,578,'5.4. Đánh giá hệ thống hỏi đáp')
pair(114,579,'5.4.1. Phiên bản và phạm vi thực nghiệm')
add(580,'Phép thử ứng dụng tháng 12/2026 gồm đợt nghiệm thu ban đầu và đợt hồi quy sau điều chỉnh. Phụ lục A.9 phân biệt hai nhóm theo tệp kết quả và mã kiểm tra. Có thể đối chiếu phản hồi đã lưu nhưng chưa xác nhận được toàn bộ mã nguồn và môi trường tại từng lần chạy. Các kết quả sau đây chỉ áp dụng cho những đợt thử đó.')
add(580,'Khác với RQ1 và RQ2, ứng dụng tự phân tích câu hỏi. Thử nghiệm trên chỉ mục dựng sẵn bắt đầu từ bước đặt câu hỏi. Phép thử tải tệp kiểm tra riêng khả năng tiếp nhận tài liệu. Việc thay đổi giao diện hoặc quy tắc phản hồi về sau cần được kiểm thử trên phiên bản tương ứng.')
def h5(i,n,s):field(i,116,f'5.4.{n}. '+s)
move(592,580)
pair(115,592,'5.4.2. Tập kiểm thử và tiêu chí đánh giá')
add(580,'Trong 82 ca hỏi đáp, 50 ca yêu cầu trả lời và 18 ca yêu cầu từ chối được chấm tự động. Chín ca lịch sử và năm câu chính sách nằm ngoài mẫu số 68. Trong 68 ca, có 56 ca dùng FPT hợp nhất quý I/2026 và 12 ca dùng báo cáo công ty mẹ FPT quý II/2026. Việc lặp lại hai nguồn đã dùng khi phát triển giới hạn ý nghĩa của kết quả.')
add(580,'Một lượt đạt khi thỏa mọi điều kiện áp dụng về số, kỳ, đơn vị, phạm vi, trích dẫn và phép tính. Đối với ca từ chối, bộ chấm yêu cầu có thông báo, không trả số đã xác nhận và không kèm trích dẫn. Trích đoạn hiển thị đúng vẫn có thể bị đánh trượt nếu thiếu trường cấu trúc. Bộ 81 câu truy hồi và mười kịch bản hội thoại được chấm riêng.')
h5(580,3,'Đánh giá khả năng truy hồi bằng chứng')
move(595,580)
add(580,'Ở cùng chế độ ON, truy hồi thích ứng bổ sung đủ nhóm cho Q009 (lợi nhuận sau thuế FPT), Q047 (tiền gửi có kỳ hạn FPT) và Q089 (phạm vi và kết luận soát xét VNM), nhưng làm mất trạng thái đủ ở Q052. Mức tăng ròng là hai câu và năm đơn vị bằng chứng. Nhánh thích ứng được phép xét thêm nguồn nên kết quả 40/81 không phải Sufficiency@5 của RQ2.')
add(580,'Để xác định giới hạn của cách chấm bằng nhóm đã duyệt, với mỗi câu q, gọi m(q) là số đoạn ít nhất trong hợp của một nhóm hỗ trợ cho mỗi đơn vị bắt buộc. Quy ước m(q) vô hạn nếu có đơn vị không có nhóm. Giới hạn trên tại k (Oracle Sufficiency) bằng số câu có m(q) ≤ k chia cho 81. Có 34, 14, 1 và 1 câu lần lượt cần tối thiểu một, hai, ba và bốn đoạn. Vì vậy tại k = 5, giới hạn theo biểu diễn cố định là 50/81 (61,73%).')
add(580,'Trong 41 câu chưa đủ nhóm khi truy hồi thích ứng, 31 câu thiếu nhóm ngay trong tập đã chú giải và 10 câu có phương án hợp lệ nhưng chưa chọn đủ. Tỷ lệ 40/50 đo phần câu có thể đáp ứng bằng các nhóm này mà ứng dụng đã đáp ứng. Giới hạn trên không áp dụng cho toàn bộ nội dung trên PDF hoặc chế độ cho phép bổ sung ánh xạ kỳ.')
h5(580,4,'Đánh giá khả năng trả lời và từ chối')
edit(584,'Nguồn ảnh giao diện trong hồ sơ minh họa của bản báo cáo tháng 12/2026.')
edit(587,'Nguồn ảnh giao diện trong hồ sơ minh họa của bản báo cáo tháng 12/2026.')
edit(596,'Bảng 5.13 cho thấy sau điều chỉnh, Demo ON đạt 68/68 trường hợp hồi quy được chấm tự động. Trong đó, 50 lượt trả lời và 18 lượt từ chối đều đạt tiêu chí. Cả 82 lượt mỗi nhánh Demo có số lần gọi mô hình bằng 0. Kết quả gồm cả những câu đã dùng để điều chỉnh chương trình và không đo chất lượng sinh văn bản của mô hình ngôn ngữ.')
h5(598,5,'Đánh giá hội thoại nhiều lượt')
move(593,598);move(594,598)
add(598,'Ở lần chấm đầu, 4/10 kịch bản đạt tiêu chí chung. Khi đối chiếu lại cùng phản hồi, nhóm chấp nhận trích dẫn đúng PDF và trang cho năm câu chỉ hỏi vị trí, đồng thời sửa một giá trị kỳ vọng ở M03 theo PDF. Cả 10 kịch bản đạt tiêu chí theo từng lượt sau chấm lại. Sự khác biệt bắt nguồn từ cách chấm và đáp án kỳ vọng.')
h5(598,6,'Kiểm thử xử lý tài liệu bổ sung')
move(600,598)
add(598,'Ba tài liệu DBC, LBM và VTD thuộc Final, nằm ngoài tám PDF của RQ. Sau khi đã dùng chúng để sửa lỗi, nhóm chạy lại dịch vụ trên PDF và chỉ mục đã nhập. Tiêu chí là có giá trị mong đợi trong phản hồi và trích đúng tài liệu, trang vật lý. Phép kiểm tra này không đo lại thời gian nhập lần đầu.')
h5(598,7,'Đánh giá hiệu năng và kiểm thử ứng dụng')
edit(598,'Trên chỉ mục dựng sẵn, trung vị và phân vị 95 của độ trễ nội bộ lần lượt là 72,07 và 118,56 ms ở Demo OFF, 65,27 và 84,01 ms ở Demo ON (82 lượt mỗi nhánh). Các phép đo loại thời gian tải PDF và truyền qua trình duyệt. Đợt hồi quy lưu 230 kiểm thử phần mềm đạt và 3/3 ca Chrome đạt, gồm ca sửa số nợ của FPT sau khi tải lại trang.')
add(601,'Trong năm lượt gọi mô hình mỗi nhánh, trung vị và phân vị 95 lần lượt là 2,88 và 3,74 giây ở OFF, 2,75 và 3,83 giây ở ON. Mẫu nhỏ và điều kiện nạp mô hình chưa được tách riêng. Các con số này bao gồm phản hồi chưa xác minh được nội dung.')
h5(601,8,'Phân tích lỗi và giới hạn')
add(601,'Ở Q052, dòng tiền và các khoản tương đương tiền của HPG vẫn đứng đầu nhưng không nằm trong tập bằng chứng cuối của nhánh thích ứng. Khi kiểm tra lại bằng mã phát triển, chỉ tiêu 110 có giá trị 821.809.167.327 VND, còn hai dòng thành phần trích được là 70.509.167.327 và 1.300.000.000 VND. Tổng không khớp khiến bộ kiểm tra chỉ giữ vị trí nguồn. Dấu vết lịch sử xác nhận sự thay đổi tập chọn nhưng chưa đủ để khẳng định duy nhất nguyên nhân này.')
add(601,'Ở B065, câu hỏi yêu cầu thời điểm ghi nhận cổ tức và lợi nhuận được nhận. Trang vật lý 19 của báo cáo FPT hợp nhất quý II/2025 nêu điều kiện ghi nhận lãi từ các khoản đầu tư khi Tập đoàn có quyền nhận khoản lãi. Bản ghi truy hồi chứa đoạn này, nhưng Ollama ON dẫn khoảng từ 01/01 đến 30/06/2025 ở trang 39 và ngày 30/06/2025 ở trang 33. Kỳ trình bày và ngày ghi số phải trả không giải thích điều kiện ghi nhận. Đây là một ca chính sách ngoài 68 ca tự động, minh họa giới hạn của kiểm tra số và trích dẫn.')
edit(601,'Kết quả cho thấy cần đánh giá riêng khả năng nhận diện yêu cầu, lựa chọn nguồn và diễn giải. Với mẫu hồi quy tập trung trên FPT và số câu chính sách hạn chế, chưa có căn cứ ước lượng độ chính xác trên doanh nghiệp mới hoặc tỷ lệ lỗi ngữ nghĩa của mô hình.')
add(611,'Về ứng dụng, việc tự phân tích câu hỏi có thể làm mất một ràng buộc ngay trước khi xếp hạng. Đối chứng RQ1 và RQ2 đã cố định thông tin nguồn phía câu hỏi nên không phản ánh sai số này. Độ đầy đủ của nhóm đoạn cũng chưa xác nhận người đọc hoặc mô hình diễn giải đúng. Việc kiểm tra lại được đầu ra đã lưu cần được phân biệt với việc tái tạo từng lượt trên đúng phiên bản phần mềm ban đầu.')
edit(616,'Nhóm đã chấm lại 18.105 bản ghi Final v1 từ dự đoán đã lưu và đối chiếu các chỉ số RQ1, RQ2 từ thứ hạng cố định. Kết quả khớp với hồ sơ tham chiếu. Phép kiểm tra này chưa tái lập toàn bộ quá trình suy luận từ PDF trên máy độc lập.')
edit(617,'Với ràng buộc câu hỏi đã chú giải, Soft ON đạt Recall@5 là 63,33% trên 87 câu và đáp ứng đủ bằng chứng sử dụng được cho 39/81 câu RQ2. Cả bảy câu cải thiện đều thuộc FPT. Trong đợt hồi quy tháng 12/2026, Demo ON đáp ứng 68/68 ca tự động trên hai PDF FPT mà không gọi mô hình ngôn ngữ. Truy hồi thích ứng đạt 40/81 câu đủ nhóm. Khả năng xử lý báo cáo mới và độ đúng ngữ nghĩa vẫn cần đánh giá riêng.')
edit(660,'Gói SGSTR_REVIEWER_ARTIFACT.zip trong thư mục v2_audit đi kèm báo cáo được truy xuất từ commit lịch sử 546600b. Gói gồm dữ liệu đã trích xuất, Gold, dự đoán, bộ chấm và kết quả đối chiếu. Mã SHA-256 của tệp ZIP bắt đầu bằng 3f40e83f1c58edac. Giải nén gói và mở PowerShell tại thư mục chứa reproduce.py.')
edit(661,'Dùng Python 3.12 và NumPy cho kiểm tra kèm lấy mẫu lại. Mỗi lệnh dưới đây cần thư mục đích mới.')
edit(662,'python -B reproduce.py --out replay')
edit(663,'python -B reproduce.py --out replay_bootstrap --bootstrap')
edit(664,'Sau kiểm tra mã băm và tập định danh, bộ chấm đối chiếu 3.621 bản ghi cho mỗi cấu hình trong năm cấu hình thực thi. Mốc Extracted dùng kỳ gốc trong cùng hồ sơ. Lệnh thứ hai kiểm tra thêm các khoảng lấy mẫu lại theo PDF. Tệp REPLAY_VALIDATION.json ghi kết quả. Gói này phục vụ chấm lại từ dự đoán, chưa xác nhận có thể tái tạo toàn bộ OCR và suy luận.')
edit(689,'Manifest phương pháp xác định phiên bản tham chiếu. Hồ sơ dự đoán và bảng số liệu lịch sử được lưu trong cây kết quả của commit 546600b. Bản chấm lại sử dụng các tệp trong gói ở Mục A.1.1. Đối với RQ1, báo cáo chú giải vòng đầu còn bốn cặp chưa quyết định. Bản chính thức sử dụng nhãn và nhật ký phân xử trong data/gold/rq1/final_top100.')
edit(719,'Thư mục nguồn chứa thứ hạng, còn kết quả tham chiếu nằm tại vị trí ở Bảng A.1. Chọn thư mục đích mới và đối chiếu nội dung hai tệp RQ1_METRICS.json, RQ2_METRICS.json sau khi đọc JSON. Cả hai có trạng thái OFFICIAL_FROZEN_TOP100. Tùy chọn --current-gold chỉ dùng để đối chiếu theo nhãn hiện có, không thay thế --official.')
edit(747,'Mỗi ô ghi ước lượng gốc và khoảng phân vị 95% trong ngoặc vuông. Đpt là điểm phần trăm. Các khoảng đã được đối chiếu bằng tùy chọn --bootstrap của gói chấm lại Final v1 tại Mục A.1.1.')
field(725,139,'A.9. Hồ sơ phiên bản chatbot thực nghiệm',458,97)
for n,(title,s) in enumerate([
('Định danh phiên bản và tính toàn vẹn','Hồ sơ SGSTR-chatbot-evidence-20261224-25 lưu tại results/chatbot/experimental-release. Tệp MANIFEST.json liệt kê đường dẫn và SHA-256. Kết quả nghiệm thu ban đầu thuộc thư mục final_acceptance (mốc lưu ff1defc), kết quả hồi quy và đối chứng thuộc revision (mốc lưu 4345dfc). Hai mã Git xác định nơi lưu hiện vật. Chưa có bản kê mã nguồn và thay đổi chưa ghi nhận gắn trực tiếp với từng lượt thực thi.'),
('Cấu hình xử lý tài liệu','Hồ sơ nghiệm thu ban đầu ghi Tesseract 5.4.0, 250 DPI, tiếng Việt và tiếng Anh. Mã bổ sung lưu cùng đợt hồi quy dùng ảnh xám 300 DPI, loại đường kẻ rồi nhận dạng lại một số trang bảng. Kết quả được giữ tạm theo tệp, thời điểm sửa, trang, chương trình và phiên bản xử lý. Bộ hỏi đáp dựng sẵn bỏ qua tải tệp. Dữ liệu đầu vào của từng phép thử được liệt kê trong hồ sơ kèm theo.'),
('Cấu hình truy hồi và xếp hạng','Cấu hình tham chiếu dùng BM25 lấy 100 ứng viên và Soft với hệ số 0,5, độ sâu xếp hạng 30. Ở đối chứng cố định, tham số top_k bằng 5. Ở chế độ thích ứng, top_k để trống, bộ chọn có thể xét các mốc cách nhau năm vị trí, tìm thêm theo chỉ tiêu thiếu và đối chiếu dòng cùng bảng. Khi chấm, nhóm chỉ tính đoạn đã chọn, loại gợi ý vị trí và yêu cầu đủ mọi thành viên của ít nhất một nhóm cho từng đơn vị.'),
('Cấu hình sinh câu trả lời','Các lượt Demo dùng quy tắc hoặc trích đoạn. Lượt Ollama chọn Qwen3 4B Q4_K_M, nhiệt độ 0 và tắt tra cứu web. Mã điều chỉnh giới hạn bốn đoạn, mỗi đoạn tối đa 800 ký tự trích dẫn, kèm trường số và kỳ. Ngữ cảnh đặt 4.096 token, ngân sách sinh 220 token, giữ mô hình 15 phút. Chỉ dẫn yêu cầu trả lời bằng tiếng Việt, dẫn nguồn và tránh tự gán kỳ. Không có bản sao đầy đủ lời nhắc thực tế của từng lượt.'),
('Chính sách kiểm chứng và phản hồi','Bộ kiểm tra so khớp số, kỳ và định danh trích dẫn. Dữ kiện xung đột có thể bị loại khỏi phép tính. Khi thiếu thông tin, hệ thống có thể trả phần xác minh được hoặc yêu cầu làm rõ. Mã lưu cùng đợt sau đặt giới hạn 15 giây cho diễn giải Ollama trên PDF và chuyển sang trích nguồn khi quá hạn. Giới hạn quan sát của chương trình thử là 18 giây. Hai ngưỡng phục vụ hai mục đích khác nhau.'),
('Bộ kiểm thử và tiêu chí chấm','Trong 68 lượt tự động, 15 lượt tra cứu, 10 so sánh, 10 tính toán, 10 phân biệt quý với lũy kế và 5 phân tích tạo thành 50 câu cần trả lời. Mười ca thiếu dữ liệu, năm ca phạm vi và ba ca lịch sử yêu cầu từ chối. Bộ chấm kiểm tra theo giá trị mong đợi và trang nguồn. Chín câu lịch sử và năm câu chính sách còn lại được lưu riêng. Phân tích B065 là đối chiếu trường hợp, chưa phải đánh giá ngữ nghĩa toàn bộ nhóm.'),
('Hướng dẫn tái lập thực nghiệm','Đối chiếu mã băm trước khi kiểm tra. Từ thư mục dự án, chạy lệnh dưới đây sau khi chuẩn bị hai kết quả chấm lại theo hướng dẫn trong REPRODUCIBILITY.md. Công cụ đọc các bản ghi ứng dụng và tính lại số đếm, phân vị cùng chênh lệch theo câu. Để chạy hệ thống phát triển, sử dụng Mục A.8.2 và lưu đầu ra mới. Môi trường nghiệm thu ban đầu là Windows, Python 3.12.6, 16 luồng CPU, GPU RTX 4060 8 GB. Chưa xác nhận đầy đủ trạng thái máy ở từng lần chạy sau.')],1):
 field(725,139,f'A.9.{n}. '+title)
 add(725,s)
add(725,'python output/sgstr_thesis/v2_audit/verify.py').style='SG Code'
for table in d.tables:
 for row in table.rows:
  for c in row.cells:
   for para in c.paragraphs:
    if len(table.rows)<=8 and row._tr is not table.rows[-1]._tr and len(c.text)<165:
     para.paragraph_format.keep_with_next=True
for row in d.tables[0].rows:
 for cell in row.cells:
  for para in cell.paragraphs:
   para.paragraph_format.space_after=para.paragraph_format.space_before=Pt(1)
for para in d.paragraphs:
 if para.text.startswith('Đối chiếu mã băm trước khi kiểm tra'):
  para.paragraph_format.keep_together=para.paragraph_format.keep_with_next=True
d.save(dest)
print(dest,len(d.tables),len(d.inline_shapes))

