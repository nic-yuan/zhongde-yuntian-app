export const yuan = (cent: number) => (cent / 100).toFixed(2);

export const dt = (value: string | null | undefined) =>
  value ? value.replace("T", " ").slice(0, 16) : "—";

export const dateOnly = (value: string | null | undefined) =>
  value ? value.slice(0, 10) : "—";

export const pct = (value: number) => `${(value * 100).toFixed(1)}%`;

export const mu = (value: number) => `${value} 亩`;

export const statusText: Record<string, string> = {
  draft: "草稿",
  online: "已上线",
  paused: "已暂停",
  planned: "计划",
  growing: "生长中",
  harvest_ready: "待采收",
  harvested: "已采收",
  qc_passed: "品控通过",
  rejected: "已拒收",
  closed: "已关闭",
  generated: "已生成",
  published: "已发布",
  off_shelf: "已下架",
  created: "已创建",
  paid: "已支付",
  picking: "分拣中",
  shipped: "运输中",
  delivered: "已签收",
  after_sale: "售后中",
  pending: "待处理",
  picked: "已分拣",
  arrived: "已到货",
  delayed: "已延误",
  returned: "已退回",
};

export const conclusionText: Record<string, string> = {
  product_quality: "商品质量",
  logistics: "物流履约",
  description_mismatch: "描述不符",
  buyer_reason: "买家原因",
  unknown: "待人工复核",
};

export const taskTypeText: Record<string, string> = {
  harvest: "采收",
  listing: "上架",
  content: "内容",
  fulfillment: "履约",
  after_sale: "售后",
};
export const qcItemText: Record<string, string> = {
  sugar_brix: "糖度",
  fruit_diameter_mm: "果径",
  defect_ratio: "缺陷率",
  leaf_width_mm: "叶宽",
  yellow_leaf_ratio: "黄叶率",
  egg_weight_g: "蛋重",
  crack_ratio: "破损率",
};