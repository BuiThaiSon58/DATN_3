(() => {
  const weeks = [["17/08/2026", "23/08/2026", "Soạn đề cương RQ1 và xác định các trường thông tin nguồn cần kiểm tra.", "Soạn hướng dẫn gán nhãn theo PDF và chuẩn bị bộ câu hỏi."], ["24/08/2026", "30/08/2026", "Soạn hướng dẫn gán nhãn, khởi tạo kho mã và cập nhật câu hỏi. Phụ trách chính việc gán nhãn Gold, bắt đầu với RQ1.", "Xây dựng quy trình xử lý PDF và truy hồi."], ["31/08/2026", "06/09/2026", "Triển khai OCR, phân đoạn và chuẩn hóa thông tin nguồn. Tích hợp BM25, lọc cứng và xếp hạng mềm.", "Chuẩn bị tập ứng viên và gán nhãn mức độ liên quan."], ["07/09/2026", "13/09/2026", "Gán nhãn mức độ liên quan cho các đoạn RQ1, chuẩn hóa thông tin nguồn để Tài đối chiếu với PDF.", "Hoàn thiện quy trình và chuẩn bị chạy RQ1a."], ["14/09/2026", "20/09/2026", "Lưu phiên bản mã xử lý, chạy RQ1a và so sánh các cấu hình lọc, xếp hạng.", "Kiểm tra các nhãn được phản hồi, phân biệt lỗi trích xuất với lỗi gán nhãn."], ["21/09/2026", "27/09/2026", "Rà các trường hợp sai kỳ và sai loại báo cáo trong kết quả truy hồi.", "Kiểm tra ảnh hưởng của lọc cứng đến các đoạn liên quan."], ["28/09/2026", "04/10/2026", "Phân tích những trường hợp lọc cứng loại mất bằng chứng liên quan.", "Chạy RQ1b với thông tin nguồn trích xuất tự động."], ["05/10/2026", "11/10/2026", "Chạy RQ1b trên provenance trích xuất tự động. Bổ sung phân tích lỗi, kiểm định thống kê và rà các trường hợp lọc mất bằng chứng.", "Dựa vào yêu cầu RQ2 để gán nhãn từng đoạn và lập nhóm bằng chứng."], ["12/10/2026", "18/10/2026", "Phân tích lỗi sai kỳ ở RQ1b. Gán nhãn mức hỗ trợ của từng đoạn theo yêu cầu RQ2 và xác định các nhóm cần ghép nhiều đoạn.", "Dùng các ca sai kỳ để thiết kế RQ1c. Kiểm tra các nhóm RQ2 còn vướng."], ["19/10/2026", "25/10/2026", "Từ lỗi sai kỳ ở RQ1b, triển khai RQ1c và hai phương pháp đối chứng. Đề xuất SG-STR để kiểm chứng kỳ theo PDF. Chuẩn bị thứ hạng cho RQ2.", "Hoàn thiện nhãn sau rà soát và chạy thử hai chỉ số RQ2."], ["26/10/2026", "01/11/2026", "Hoàn thiện nhãn hỗ trợ một phần sau khi nhận kết quả rà soát. Chạy thử Coverage@k và Sufficiency@k trên 81 câu, 155 đơn vị bằng chứng.", "Phân tích giới hạn của tập ứng viên RQ2 và các lỗi gán kỳ trong RQ1c."], ["02/11/2026", "08/11/2026", "Bổ sung mã chấm RQ2. Phụ trách gán nhãn giá trị–kỳ cho Gold Development, đối chiếu từng ô với tiêu đề cột và trang PDF.", "Kiểm tra thứ tự ô số và cập nhật nhãn kỳ khi có đủ căn cứ từ PDF."], ["09/11/2026", "15/11/2026", "Phát triển SG-STR từ RQ1c. Rà cách định vị dòng (E1) và khôi phục kỳ (E2). Kiểm tra nhãn theo thứ tự cột. Rà giới hạn của tập BM25 Top 30 trong RQ1 và RQ2.", "Kiểm thử quy tắc A (ngày số dư), B (ghép hai mốc) và C (suy ngày đầu từ thời lượng)."], ["16/11/2026", "22/11/2026", "So sánh ABC với Semantic V3 trên 812 dòng Development. Kiểm tra C7/C8 và các trường hợp V2 chưa giải được kỳ.", "Gán nhãn giá trị–kỳ trên 35 PDF Adaptation, ưu tiên các dòng số dư đầu kỳ."], ["23/11/2026", "29/11/2026", "So sánh SG-STR v1.0 và v1.1. Đối chiếu 36 trường hợp Tài rà soát với PDF BID và GAS. Sửa 33 nhãn đầu kỳ, giữ 3 nhãn cũ và chấm lại trên Gold Adaptation bản 124.", "Tổng hợp căn cứ chọn v1.1, chuẩn bị khóa phương pháp trước khi chấm Final."], ["30/11/2026", "06/12/2026", "Khóa cấu hình SG-STR. Hoàn tất gán nhãn Gold Final v1 theo PDF, loại 48 trong 3.669 dòng. Khóa Gold và chấm 3.621 dòng.", "Chấm sáu cấu hình trên Final v1 và kiểm tra ảnh hưởng của OCR trên Final v2."], ["07/12/2026", "13/12/2026", "Tổng hợp Final v1, kiểm tra đồng bộ nhãn Final v2 để đánh giá độ nhạy OCR. Rà phương án chuyển BM25 Top 30 sang Top 100, giữ tối đa 30 đoạn sau xếp hạng Hard hoặc Soft.", "Giữ các nhãn RQ1 khớp mã cặp và gán nhãn phần mở rộng của RQ1, RQ2."], ["14/12/2026", "20/12/2026", "Chạy thử Hard và Soft khi bật, tắt SG-STR v1.1 trên 100 ứng viên BM25. Kế thừa 2.610 nhãn RQ1, phụ trách gán nhãn 6.090 cặp bổ sung và cập nhật Gold RQ2. Xây dựng API FastAPI cho webapp để nhận và lưu PDF, tích hợp OCR, phân đoạn, kiểm chứng kỳ bằng SG-STR và lập chỉ mục BM25.", "Khóa Gold sau phân xử, chạy đánh giá chính thức và chuyển kết quả cho Tài lập biểu đồ. Kiểm tra trích dẫn và xử lý hội thoại nhiều lượt."], ["21/12/2026", "27/12/2026", "Cập nhật 4 cặp cuối sau phân xử, chốt 8.700 cặp RQ1 và 6.482 cặp RQ2. Chạy BM25 và bốn cấu hình Hard, Soft. Tích hợp chế độ Demo và mô hình ngôn ngữ vào webapp. Cải tiến truy hồi thích ứng theo chỉ tiêu, kiểm tra kỳ và trang nguồn. Xử lý bổ sung số liệu và tính lại tỷ lệ qua nhiều lượt. Tổng hợp kết quả nghiệm thu chatbot và chấm lại RQ1, RQ2, Final v1 từ dữ liệu đã lưu.", "Kiểm tra hướng dẫn chạy webapp, dữ liệu và mã băm của gói bàn giao trước khi nộp."]], owner = "Bùi Thái Sơn - 52300058";
  const table = () => document.querySelector("#DivNoiDung #tableTienDo_");
  if (!table()) return alert("Hãy mở trang tiến độ trước.");
  document.querySelector("#nk-helper #closeNK")?.click();
  const panel = document.createElement("div");
  panel.id = "nk-helper";
  panel.style.cssText = "position:fixed;bottom:12px;right:12px;z-index:2147483646;background:white;color:#15324c;padding:15px;width:330px;max-width:90vw;font:14px/1.5 Arial;border:2px solid #0061ad;box-shadow:0 4px 24px #0003;border-radius:10px";
  panel.innerHTML = '<button id="closeNK" style="float:right">×</button><b>'+owner+'</b><br><label><input type="checkbox" checked> Điền cả “Tiếp tục thực hiện”</label><br><button id="fixNK">Xếp đúng 19 tuần</button><br><button id="bulkNK">Điền các dòng trống</button> <button id="scanNK">Kiểm tra</button><hr style="margin:9px 0"><select style="width:100%"></select><button id="singleNK">Chọn dòng để điền tuần này</button><div role="status" style="white-space:pre-line;margin-top:6px"></div>';
  document.body.append(panel);
  const el = s => panel.querySelector(s), sel=el("select"), msg=el('[role=status]');
  for(const b of panel.querySelectorAll("button,select")) b.style.cssText+=";color:#fff;background:#0061ad;border:0;border-radius:4px;padding:6px;margin-top:5px;cursor:pointer;font-size:13px";
  weeks.forEach((w,i)=>sel.add(new Option("Tuần "+(i+1)+"  ·  "+w.slice(0,2).join(" – "),i)));
  const fields=["startdate","enddate","dathuchien","tieptucthuchien"];
  const dates = s => (s.match(/\d{1,2}\/\d{1,2}\/\d{4}/g)||[]).map(d=>d.split("/").map(n=>n.padStart(2,"0")).join("/"));
  const day = s => s.split("/").reverse().join("");
  const overlap = (x,w)=>day(x[0])<=day(w[1]) && day(w[0])<=day(x[1]);
  function rows(){
    if(!table()) throw Error("Không tìm thấy bảng tiến độ.");
    return Array.from(table().querySelectorAll("tbody tr.trRow"),tr=>{
      const inputs=fields.map(n=>tr.querySelector('[name="'+n+'"]'));
      const open=inputs.every(Boolean);
      const values=open?inputs.map(x=>x.value.trim()):[];
      const period=dates(open?values.slice(0,2).join(" "):tr.cells[0].innerText);
      return {tr,inputs,open,period,blank:open&&values.every(v=>!v)};
    });
  }
  function matches(r,i){
    return !!weeks[i] && r.period.join()===weeks[i].slice(0,2).join();
  }
  function report(prefix=""){
    const rs=rows();
    const wrong=rs.flatMap((r,i)=>!r.blank&&!matches(r,i)?[i+1]:[]);
    const count=rs.filter(matches).length;
    msg.textContent=prefix+"Đúng vị trí "+count+"/19 tuần (kể cả chưa lưu)."+
      (wrong.length?"\nSai lịch ở dòng "+wrong.join(", ")+".":"")+
      (rs.length<19?"\nThêm "+(19-rs.length)+" dòng trên trang.":"")+
      "\nKiểm tra trước khi bấm Lưu từng dòng.";
    const next=rs.findIndex((r,i)=>!matches(r,i));
    if(next>=0&&next<19)sel.value=next;
  }
  function fill(r,w){
    const count=el("input").checked?4:3;
    r.inputs.slice(0,count).forEach((x,i)=>{
      if(x.disabled||x.readOnly||!x.isConnected||x.type!=="text"||(x.maxLength>=0&&w[i].length>x.maxLength)) throw Error("Ô bị khóa, sai kiểu hoặc vượt giới hạn. Hãy kiểm tra dòng.");
    });
    r.inputs.slice(0,count).forEach((x,i)=>{
      const jq=window.jQuery;
      if(i<2&&jq&&jq.fn.datepicker&&jq(x).data("datepicker")) jq(x).datepicker("update",w[i]);
      x.value=w[i];
      for(const type of ["input","change"]) x.dispatchEvent(new Event(type,{bubbles:true}));
    });
    if(r.inputs.slice(0,count).some((x,i)=>!x.isConnected||x.value!==w[i]))throw Error("Trang đã thay đổi dữ liệu. Kiểm tra dòng vừa điền.");
  }
  function run(fn){try{fn()}catch(e){msg.textContent=e.message}}
  let pick=null;
  function stop(){if(pick)document.removeEventListener("click",pick,true);pick=null}
  el("#closeNK").onclick=()=>{stop();panel.remove()};
  el("#scanNK").onclick=()=>{stop();run(()=>report())};
  function ordered(replace){
    stop();run(()=>{
      const rs=rows(), n=el("input").checked?4:3;
      if(rs.length!==19)throw Error("Bảng có "+rs.length+" dòng. Cần đúng 19 dòng để điền theo thứ tự.");
      const locked=rs.flatMap((r,i)=>!r.open&&!matches(r,i)?[i+1]:[]);
      if(locked.length)throw Error("Bấm bút chì để mở các dòng "+locked.join(", ")+" rồi thử lại.");
      if(!replace&&rs.some((r,i)=>!r.blank&&!matches(r,i)))throw Error("Có dòng lệch lịch. Hãy chọn Xếp đúng 19 tuần trước.");
      const edits=rs.map((r,i)=>({r,i})).filter(({r,i})=>r.open&&(replace||r.blank)&&r.inputs.slice(0,n).some((x,j)=>x.value!==weeks[i][j]));
      if(!edits.length)return report("Không có dòng cần điền.\n");
      const changed=edits.filter(({r})=>!r.blank).map(({i})=>i+1);
      for(const {r,i} of edits)for(const [j,x] of r.inputs.slice(0,n).entries()){
        if(x.disabled||x.readOnly||x.type!=="text"||(x.maxLength>=0&&weeks[i][j].length>x.maxLength))throw Error("Kiểm tra ô bị khóa hoặc giới hạn độ dài ở dòng "+(i+1));
      }
      if(!confirm(owner+"\nĐiền "+edits.length+" dòng theo thứ tự từ trên xuống, 17/08 đến 27/12/2026."+
        (changed.length?"\nThay ngày và nội dung đang nhập ở dòng "+changed.join(", ")+".":"")+
        (n===3?"\nGiữ nguyên cột Tiếp tục thực hiện.":"\nĐiền cả hai cột công việc.")+
        "\nChưa lưu lên hệ thống. Tiếp tục?"))return;
      for(const {r,i} of edits)fill(r,weeks[i]);
      const after=rows();
      if(after.length!==19||after.some((r,i)=>!matches(r,i))||edits.some(({i})=>!after[i].open||after[i].inputs.slice(0,n).some((x,j)=>x.value!==weeks[i][j])))throw Error("Trang đã đổi dữ liệu. Kiểm tra lại trước khi lưu.");
      report("Đã điền "+edits.length+" dòng.\n");
    });
  }
  el("#fixNK").onclick=()=>ordered(true);
  el("#bulkNK").onclick=()=>ordered(false);
  el("#singleNK").onclick=()=>{
    stop();const idx=Number(sel.value),w=weeks[idx];
    msg.textContent="Bấm vào ô Đã thực hiện ở dòng đang sửa. Nếu dòng đã lưu, bấm bút chì trước.";
    pick=e=>{
      const tr=e.target.closest("tr.trRow");
      if(!tr||!table()?.contains(tr)||!e.target.matches('[name="dathuchien"]'))return;
      e.preventDefault();e.stopPropagation();stop();
      run(()=>{
        const rs=rows(),r=rs.find(z=>z.tr===tr);
        if(rs.indexOf(r)!==idx)throw Error("Hãy chọn dòng "+(idx+1)+" cho tuần này.");
        if(!r?.open)throw Error("Chưa mở chỉnh sửa dòng.");
        if(rs.some(z=>z!==r&&z.period.length===2&&overlap(z.period,w)))throw Error("Trùng thời gian với dòng khác. Kiểm tra lại trước.");
        if(!confirm(owner+" · Tuần "+(idx+1)+"\n"+w.slice(0,2).join(" – ")+"\n"+w[2]+"\n\n"+(r.blank?"Điền dòng này?":"Thay nội dung đang có ở dòng này?")))return;
        fill(r,w);report("Đã điền tuần "+(idx+1)+".\n");
      });
    };
    document.addEventListener("click",pick,true);
  };
  report();
})();