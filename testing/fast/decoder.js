// W01 F1 local teaching CSV reader. No network, storage or serial access.
(function () {
  "use strict";
  const HEADER = "profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags,crc16";
  const ALERTS = ["A 峰值偏高", "A 激励响应异常", "B 峰值偏高", "B 激励响应异常",
    "时序失效丢组", "发送队列丢组", "A 比较器事件", "B 比较器事件"];
  const MAX_BYTES = 8*1024*1024, MAX_LINES = 100000;
  const DECIMAL = /^(?:0|-?[1-9][0-9]{0,9})$/;
  const ASCII = /^[\x00-\x7f]*$/;

  // Table for CRC-16/IBM-3740. The comma before the checksum is excluded.
  const crcTable = new Uint16Array(256);
  for (let byte=0; byte<256; ++byte) {
    let c = byte << 8;
    for (let i=0; i<8; ++i) c = (c<<1) ^ ((c&0x8000) ? 0x1021 : 0);
    crcTable[byte] = c;
  }
  function checksum(s) {
    let crc = 0xffff;
    for (let i=0; i<s.length; ++i)
      crc = ((crc<<8)&65535) ^ crcTable[(crc>>>8)^s.charCodeAt(i)];
    return crc.toString(16).toUpperCase().padStart(4,"0");
  }

  function channel(h,l,p,dn,dx,name) {
    function fail() { throw new Error(name+" 路统计无法由 40 对样本产生"); }
    if (h<0 || l<0 || h>p || l>p || p>1023 || dn < -p || dx>p || dn>dx) fail();

    // A peak on the high (low) side may be paired with the maximum
    // (minimum) difference by exchanging differences. Reserve those two
    // extreme pairs. The remaining 38 differences can be balanced within
    // one count of each other. For a fixed total difference, the two sums
    // can move together within the available common increment capacity.
    const baseH = Math.max(0,dn) + Math.max(0,dx);
    const baseL = Math.max(0,-dn) + Math.max(0,-dx);
    const cap = 40*p - Math.abs(dn) - Math.abs(dx);
    // To reach peak we must spend at least one of these common increments.
    const cost = Math.min(dx>=0 ? p-dx : Infinity, dn<=0 ? p+dn : Infinity);
    const hMin = Math.max(h*40-20, baseH+cost), hMax = Math.min(h*40+19, baseH+cap);
    const lMin = Math.max(l*40-20, baseL+cost), lMax = Math.min(l*40+19, baseL+cap);
    const dMin = Math.max(39*dn+dx, hMin-lMax);
    const dMax = Math.min(39*dx+dn, hMax-lMin);
    if (hMin>hMax || lMin>lMax || dMin>dMax) fail();
    return Number(p>=580) + 2*Number(dn<=25 || dx>=120);
  }

  function decode(line) {
    if (typeof line!=="string" || line.length>87 || !ASCII.test(line))
      throw new Error("非 ASCII 帧或行过长");
    const cols = line.split(",");
    if (cols.length!==15 || cols[0]!=="F1") throw new Error("需要独立的 F1 十五列格式");
    const crc16 = cols[14];
    if (!/^[0-9A-F]{4}$/.test(crc16) || checksum(line.slice(0,-5))!==crc16)
      throw new Error("CRC 不匹配或不是四位大写十六进制");
    for (let i=1; i<=13; ++i) {
      if (!DECIMAL.test(cols[i])) throw new Error("整数格式错误");
      cols[i] = Number(cols[i]);
    }
    const [profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags] = cols;
    if (seq<0 || seq>0xffffffff || ms!==((40*seq)>>>0))
      throw new Error("序号或逻辑时标错误");
    if (flags<0 || flags>255) throw new Error("状态位超出范围");
    const mask = channel(ha,la,pa,dna,dxa,"A") | (channel(hb,lb,pb,dnb,dxb,"B")<<2);
    if ((flags&15)!==mask) throw new Error("低四位状态和样本极值不符");
    return {profile,seq,ms,ha,la,pa,dna,dxa,hb,lb,pb,dnb,dxb,flags,crc16};
  }

  function checkSize(text) {
    if (typeof text!=="string") throw new TypeError("请传入 F1 CSV 文本");
    // Check before splitting. UTF-8 size includes invalid non-ASCII lines.
    const limit = "文件超过 8 MiB，请先分段";
    if (text.length>MAX_BYTES) throw new RangeError(limit);
    let lines=0, bytes=0;
    for (let i=0;i<text.length;++i) {
      const cp=text.codePointAt(i);
      bytes+=cp<128?1:cp<2048?2:cp<65536?3:4;
      if (cp>65535) ++i;
      if (bytes>MAX_BYTES) throw new RangeError(limit);
      if (cp===10) ++lines;
    }
    if (text && !text.endsWith("\n")) ++lines;
    if (lines>MAX_LINES) throw new RangeError("文件超过 100000 行，含各段表头");
  }

  function parse(text) {
    checkSize(text);
    const stats = {segments:0,accepted:0,errors:0,gaps:0,warnings:0};
    const rows=[], errors=[];
    let prev=null, interrupted=false, line=0;
    function reject(reason) {
      ++stats.errors;
      interrupted=true;
      if (errors.length<20) errors.push("行 "+line+" · 第 "+stats.segments+" 段 · "+reason);
    }
    for (let pos=0;pos<text.length;) {
      ++line;
      const lf = text.indexOf("\n",pos);
      const end = lf<0 ? text.length : lf;
      const next = lf<0 ? end : end+1;
      const over = next-pos>89;
      const cr = lf>=0 && end>pos && text.charCodeAt(end-1)===13;
      const s = over ? "" : text.slice(pos,end-Number(cr));
      pos=next;
      if (s===HEADER) {
        if (stats.segments && prev===null) reject("上一段只有表头或无有效帧");
        ++stats.segments;
        prev=null;
        interrupted=false;
        continue;
      }
      if (over || !ASCII.test(s)) { reject("非 ASCII 或行过长"); continue; }
      if (!stats.segments) { reject("缺少 F1 表头"); continue; }
      let row;
      try { row=decode(s); }
      catch (e) { reject(e.message); continue; }
      const {seq,flags} = row;
      const step = prev===null ? 1 : (seq-prev)>>>0;
      if (!step || step>=0x80000000) {
        reject("重复、倒序或跳变过大，请从新表头分段");
        continue;
      }
      const missing = prev===null ? seq : step-1;
      const warnings = [];
      if (interrupted) warnings.push("前方有拒收记录");
      if (missing) warnings.push(prev===null ? "段首序号 "+seq+"，前段未观测" : "缺少 "+missing+" 组");
      if ((flags&48) && !missing) warnings.push("丢组位与序号不一致");
      if (missing || (flags&48) || interrupted) ++stats.gaps;
      for (let bit=0; bit<8; ++bit) if (flags & (1<<bit)) warnings.push(ALERTS[bit]);
      if ((flags&192) && (flags&48)) warnings.push("比较器事件可来自丢组期");
      if (warnings.length) ++stats.warnings;
      rows.push({segment:stats.segments,line,missing,interrupted,warnings,...row});
      prev=seq;
      ++stats.accepted;
      interrupted=false;
    }
    if (!stats.segments) reject("无 F1 表头");
    else if (prev===null) reject("末段无有效帧");
    if (!rows.length) throw new Error("没有有效的 F1 数据。"+errors[0]);
    return {rows,stats,errors};
  }

  const api = Object.freeze({decode,parse,HEADER});
  if (typeof module==="object" && module.exports) module.exports=api;
  if (typeof window!=="undefined") window.W01F=api;
})();
