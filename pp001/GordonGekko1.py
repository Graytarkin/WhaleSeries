import os
import time
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("ETHERSCAN_API_KEY")

# 監視対象：Binance 14 ウォレットアドレス
TARGET_ADDRESS = "0x28C6c06298d514Db089934071355E5743bf21d60"

# 大口とみなすしきい値（50 ETH以上）
WHALE_THRESHOLD_ETH = 50.0

# 5分間隔（秒換算）
INTERVAL_SECONDS = 300

def get_latest_transactions(address):
    """Etherscan API V2 を使用して対象アドレスの最新トランザクションを取得"""
    url = "https://api.etherscan.io/v2/api"
    params = {
        "chainid": "1",
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 50,  # 5分間の取引漏れを防ぐため取得件数を50件に拡大
        "sort": "desc",
        "apikey": API_KEY
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get("status") == "1":
            return data.get("result", [])
        return []
    except Exception:
        return []

def analyze_and_predict():
    print(f"=========================================")
    print(f"🔮 クジラ値動き推測システム 始動")
    print(f"=========================================\n")

    while True:
        current_time = datetime.now(timezone.utc)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 過去5分間の動きを解析中...")
        
        tx_list = get_latest_transactions(TARGET_ADDRESS)
        
        # 5分間の大口データの集計用変数
        total_inflow_eth = 0.0   # Binanceへの入金総額（売り圧）
        total_outflow_eth = 0.0  # Binanceからの出金総額（買い圧）
        
        for tx in tx_list:
            if tx.get("isError") == "1":
                continue
                
            tx_time = datetime.fromtimestamp(int(tx["timeStamp"]), timezone.utc)
            time_diff = (current_time - tx_time).total_seconds()
            
            # 過去5分間（300秒以内）のデータのみを精査
            if time_diff <= INTERVAL_SECONDS:
                eth_value = int(tx["value"]) / 10**18
                
                # 大口のしきい値を超えている場合のみ集計
                if eth_value >= WHALE_THRESHOLD_ETH:
                    # パターンA: Binanceへの「入金」＝売りシグナル
                    if tx["to"].lower() == TARGET_ADDRESS.lower():
                        total_inflow_eth += eth_value
                        print(f"📥 大口入金検知: {eth_value:.2f} ETH (From: {tx['from'][:10]}...)")
                        
                    # パターンB: Binanceからの「出金」＝買いシグナル
                    elif tx["from"].lower() == TARGET_ADDRESS.lower():
                        total_outflow_eth += eth_value
                        print(f"📤 大口出金検知: {eth_value:.2f} ETH (To: {tx['to'][:10]}...)")

        # ----------------------------------------------------
        # 🔮 次の5分間の値動き推測（判定フェーズ）
        # ----------------------------------------------------
        print(f"\n--- 【5分間の集計結果】 ---")
        print(f"総入金額 (売り圧): {total_inflow_eth:.2f} ETH")
        print(f"総出金額 (買い圧): {total_outflow_eth:.2f} ETH")
        
        # 予測のロジック分岐
        if total_inflow_eth == 0 and total_outflow_eth == 0:
            print("🤖 予測結果: ➡️ 横ばい (クジラは動いていません)")
            
        elif total_inflow_eth > total_outflow_eth:
            diff = total_inflow_eth - total_outflow_eth
            print(f"🤖 予測結果: 📉 下落予測 (入金が {diff:.2f} ETH 上回っています。売り圧上昇)")
            
        elif total_outflow_eth > total_inflow_eth:
            diff = total_outflow_eth - total_inflow_eth
            print(f"🤖 予測結果: 📈 上昇予測 (出金が {diff:.2f} ETH 上回っています。供給量減少)")
            
        print("=========================================\n")
        
        # 5分待機して次のループへ
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    analyze_and_predict()
