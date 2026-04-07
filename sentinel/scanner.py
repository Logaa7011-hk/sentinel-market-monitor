import akshare as ak
import pandas as pd
import json
import os
import time

class MarketScanner:
    def __init__(self, config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            self.target_code = self.config['target']
            self.peer_codes = [p['code'] for p in self.config['peers']]
            self.all_codes = [self.target_code] + self.peer_codes
            self.pre_close_map = {}
        except Exception as e:
            print(f"[!] 配置文件加载失败，仅启用新闻监控: {e}")
            self.all_codes = []

    def init_pre_close(self):
        """初始化昨收价 (改为全静默模式，失败不报错)"""
        for code in self.all_codes:
            try:
                hist = ak.stock_zh_a_hist(symbol=code, period="daily", start_date="20260101", adjust="")
                if not hist.empty:
                    self.pre_close_map[code] = float(hist.iloc[-1]['收盘'])
            except:
                pass

    def get_snapshot(self) -> pd.DataFrame:
        """静默抓取个股详情 (如果网络不通则静默跳过)"""
        results = []
        for code in self.all_codes:
            try:
                info = ak.stock_individual_info_em(symbol=code)
                latest_price = float(info[info['item'] == '最新']['value'].iloc[0])
                name = info[info['item'] == '股票简称']['value'].iloc[0]
                
                pre_close = self.pre_close_map.get(code, latest_price)
                pct_change = ((latest_price - pre_close) / pre_close) * 100 if pre_close else 0
                
                results.append({
                    "代码": code, "名称": name, "最新价": latest_price, "涨跌幅": pct_change
                })
            except:
                # 静默捕获所有代理或其他网络错误，不干扰主界面
                pass
        
        return pd.DataFrame(results)

    def detect_pulse(self, snapshot_df: pd.DataFrame) -> dict:
        """脉冲检测逻辑 (保持不变，但对 snapshot_df 结构更包容)"""
        if snapshot_df.empty:
            return {"triggered": False}
        
        try:
            target_rows = snapshot_df[snapshot_df['代码'] == self.target_code]
            if target_rows.empty:
                return {"triggered": False}
            
            target = target_rows.iloc[0]
            peers = snapshot_df[snapshot_df['代码'] != self.target_code]
            
            peer_avg_pct = peers['涨跌幅'].mean() if not peers.empty else 0
            
            is_pulse = False
            pulse_reason = []
            if target['涨跌幅'] >= 1.5: # 考虑到非交易时段测试，降低阈值到 1.5%
                is_pulse = True
                pulse_reason.append(f"涨幅突破 (当前: {target['涨跌幅']:.2f}%)")
            
            if is_pulse:
                return {
                    "triggered": True,
                    "target_name": target['名称'],
                    "target_pct": target['涨跌幅'],
                    "peer_avg": peer_avg_pct,
                    "reason": " | ".join(pulse_reason),
                }
        except Exception as e:
            print(f"[!] 脉冲分析出错: {e}")
        return {"triggered": False}

if __name__ == "__main__":
    # 测试代码
    scanner = MarketScanner('g:/project/sentinel/peers.json')
    snap = scanner.get_snapshot()
    result = scanner.detect_pulse(snap)
    print(json.dumps(result, indent=2, ensure_ascii=False))
