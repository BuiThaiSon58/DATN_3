(() => {
  const weeks = [["17/08/2026", "23/08/2026", "Soạn phần RQ2 của đề cương, xác định mục tiêu đánh giá độ đầy đủ của bằng chứng.", "Mô tả yêu cầu bằng chứng và chuẩn bị câu hỏi."], ["24/08/2026", "30/08/2026", "Mô tả bài toán RQ2, chuẩn bị câu hỏi và tập báo cáo tài chính.", "Đối chiếu các đoạn ứng viên với tài liệu nguồn."], ["31/08/2026", "06/09/2026", "Chuẩn bị PDF theo câu hỏi và tiếp nhận nhiệm vụ rà soát nhãn Gold do Bùi Thái Sơn thực hiện.", "Ghi lại mã đoạn và trang PDF của các nhãn cần kiểm tra."], ["07/09/2026", "13/09/2026", "Rà nhãn liên quan của RQ1 theo từng câu hỏi và đối chiếu các đoạn với PDF.", "Tổng hợp kết quả chạy RQ1a theo cấu hình."], ["14/09/2026", "20/09/2026", "Lập biểu đồ RQ1a và đối chiếu khác biệt giữa các cấu hình xếp hạng.", "Phân loại sai khác theo kỳ, loại báo cáo và mức liên quan."], ["21/09/2026", "27/09/2026", "Rà cách diễn đạt câu hỏi RQ1 và đối chiếu kỳ, loại báo cáo với yêu cầu truy hồi.", "Tổng hợp các đoạn liên quan cần đối chiếu khi lọc cứng."], ["28/09/2026", "04/10/2026", "Trình bày kết quả truy hồi RQ1 và đối chiếu các đoạn liên quan trước và sau khi lọc.", "Chuẩn bị tổng hợp kết quả RQ1b và yêu cầu gán nhãn RQ2."], ["05/10/2026", "11/10/2026", "Tổng hợp biểu đồ RQ1b. Với RQ2, xác định yêu cầu bằng chứng cho từng câu hỏi và cách ghi nhận đoạn chỉ hỗ trợ một phần.", "Rà các cặp đoạn và yêu cầu RQ2, đánh dấu trường hợp thiếu căn cứ."], ["12/10/2026", "18/10/2026", "Rà soát nhãn RQ2, đối chiếu các nhóm cần ghép nhiều đoạn với PDF. Tổng hợp những trường hợp chưa đủ căn cứ để đề nghị kiểm tra lại.", "Tổng hợp các đoạn cần ghép, ghi rõ phần còn thiếu để Sơn rà lại nhãn."], ["19/10/2026", "25/10/2026", "Tổng hợp biểu đồ RQ1c, minh họa thay đổi thứ hạng sau hiệu chỉnh kỳ và rà nhãn hỗ trợ RQ2.", "Đối chiếu các nhãn hỗ trợ một phần trước khi Sơn chấm thử RQ2."], ["26/10/2026", "01/11/2026", "Rà 146 cặp hỗ trợ một phần ở mốc thử nghiệm. Chỉ ra thông tin còn thiếu để Sơn kiểm tra trước khi chấm RQ2.", "Rà nhóm bằng chứng RQ2 và chuẩn bị ví dụ đối chiếu kỳ với PDF."], ["02/11/2026", "08/11/2026", "Tổng hợp tài liệu về gán kỳ. Rà soát nhãn Development, phân biệt ngày số dư với khoảng thời gian phát sinh.", "Đánh dấu cột có kỳ tương đối hoặc tiêu đề nhiều tầng để Sơn kiểm tra."], ["09/11/2026", "15/11/2026", "Phân tích lỗi gán kỳ trên Development. Đối chiếu nhãn với tiêu đề nhóm cột, phân biệt số quý và số lũy kế. Rà những câu thiếu bằng chứng trong BM25 Top 30 của RQ1 và RQ2.", "Chọn ví dụ để đối chiếu kết quả ABC và Semantic V3 với tiêu đề gốc."], ["16/11/2026", "22/11/2026", "Tổng hợp các ca sai kỳ từ kết quả so sánh ABC và Semantic V3 trên 812 dòng Development. Đối chiếu nhãn còn nghi vấn với PDF.", "Rà Gold Adaptation, ghi lại trang và căn cứ xác định ngày đầu kỳ."], ["23/11/2026", "29/11/2026", "Rà 36 bất đồng trên Gold Adaptation bản 91 theo PDF BID và GAS. Tổng hợp căn cứ để Sơn xem xét sửa 33 nhãn và giữ nguyên 3 nhãn chưa đủ căn cứ.", "Đối chiếu thống kê Gold Adaptation gồm 2.923 dòng được duyệt và 16 dòng loại. Chuẩn bị rà Final."], ["30/11/2026", "06/12/2026", "Chuẩn bị báo cáo SG-STR. Rà soát nhãn Final v1, đối chiếu lý do loại 48 dòng và kiểm tra danh sách 3.621 dòng được chấm từ 41 PDF.", "Đối chiếu bảng tổng hợp với kết quả từng cấu hình trước khi đưa lên slide."], ["07/12/2026", "13/12/2026", "Soạn slide, đối chiếu kết quả Final v1. Rà phạm vi nhãn cần kiểm tra khi mở rộng BM25 từ 30 lên 100 ứng viên và giữ tối đa 30 đoạn sau xếp hạng Hard hoặc Soft.", "Rà các cặp mới, ghi riêng trường hợp cần kiểm tra lại với PDF và chuẩn bị bảng so sánh."], ["14/12/2026", "20/12/2026", "Tổng hợp kết quả thử Hard và Soft khi bật, tắt SG-STR. Rà nhãn RQ1 mở rộng và nhóm bằng chứng RQ2, chuyển các trường hợp chưa rõ cho Sơn. Xây dựng giao diện webapp bằng React/Vite, kết nối FastAPI để tải và chọn PDF, theo dõi trạng thái xử lý, chọn mô hình và gửi câu hỏi.", "Đối chiếu biểu đồ với bảng kết quả. Kiểm tra cách hiển thị câu trả lời, trích dẫn và lịch sử hội thoại."], ["21/12/2026", "27/12/2026", "Lập biểu đồ RQ1 và RQ2. Soft ON tìm đủ bằng chứng cho 39/81 câu ở Top 5. Hoàn thiện giao diện webapp để hiển thị câu trả lời, kết quả kiểm chứng và trang nguồn. Kiểm thử bổ sung, sửa số liệu và mở lại phiên từ lịch sử hội thoại. Tổng hợp hồ sơ nghiệm thu chatbot và đối chiếu số liệu trên báo cáo, slide, poster.", "Rà bản in và chuẩn bị kịch bản demo tải PDF, hỏi đáp, kiểm tra nguồn và sửa số liệu."]], owner = "Phùng Thế Tài - 52300059";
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