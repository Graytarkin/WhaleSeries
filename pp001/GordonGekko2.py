import os
import time
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("YCJU1J9W1FSQZDGYXVR8DVRC8BIS91GTWG")
CG_API_KEY="CG-BR1rP7BaHacknBZbiyy1Sjwu"

# 構成設定
TARGET_ADDRESS = "0x28C6c06298d514Db089934071355E5743bf21d60" # Binance 14
WHALE_THRESHOLD_ETH = 40.0   # 【変更】しきい値を40ETHに設定（30.0にも自由に変更可能）
INTERVAL_SECONDS = 300      # 5分間隔
LOG_FILE = "whale_trading_log.txt"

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
        "offset": 50,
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

def get_binance_eth_price():
    """CoinGecko Demo API (キーあり) を使用してETH価格を取得"""
    api_key = os.getenv("CG_API_KEY")
    # キーを使用する場合の専用サブドメイン
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {
        "ids": "ethereum",
        "vs_currencies": "usd",
        "x_cg_demo_api_key": CG_API_KEY
        } 
    
    try:
        response = requests.get(url, params=params, timeout=15)
        if response.status_code == 200:
            data = response.json()
            return float(data["ethereum"]["usd"])
        else:
            print(f"❌ CoinGeckoエラー: Status {response.status_code}")
            return 0.0
    except Exception as e:
        print(f"❌ 接続失敗: {e}")
        return 0.0


def write_log(message):
    """結果をコンソールに表示し、同時にログファイルへ追記保存する"""
    print(message)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(message + "\n")

def analyze_and_backtest():
    write_log(f"=========================================")
    write_log(f"📊 クジラ推測・自動バックテストシステム V2 始動")
    write_log(f"設定: しきい値 {WHALE_THRESHOLD_ETH} ETH / 監視間隔 5分")
    write_log(f"ログ保存先: {LOG_FILE}")
    write_log(f"=========================================\n")

    # 前回の予測状態を保持する変数
    previous_prediction = None
    prediction_price = None
    prediction_time = None

    while True:
        current_time = datetime.now(timezone.utc)
        time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 1. 答え合わせフェーズ（2回目以降のループで実行）
        if previous_prediction is not None and prediction_price is not None:
            current_price = get_binance_eth_price()
            if current_price is not None:
                write_log(f"⏳ --- 5分前の推測結果の答え合わせ ({time_str}) ---")
                write_log(f"推測時の価格: ${prediction_price:.2f} -> 現在の価格: ${current_price:.2f}")
                
                # 実際の値動き
                if current_price > prediction_price:
                    actual_move = "UP"
                elif current_price < prediction_price:
                    actual_move = "DOWN"
                else:
                    actual_move = "FLAT"
                
                # 勝敗の判定
                if previous_prediction == "UP" and actual_move == "UP":
                    result_status = "🎯 【的中】 上昇予測成功！"
                elif previous_prediction == "DOWN" and actual_move == "DOWN":
                    result_status = "🎯 【的中】 下落予測成功！"
                elif previous_prediction == "FLAT" and actual_move == "FLAT":
                    result_status = "🎯 【的中】 横ばい予測成功！"
                else:
                    result_status = "❌ 【不的中】 予測が外れました。"
                
                write_log(f"出した推測: {previous_prediction} / 実際の動き: {actual_move}")
                write_log(f"判定結果  : {result_status}")
                write_log(f"--------------------------------------------------\n")

        # 2. 新しいオンチェーンデータの集計・推測フェーズ
        tx_list = get_latest_transactions(TARGET_ADDRESS)
        total_inflow_eth = 0.0
        total_outflow_eth = 0.0
        
        for tx in tx_list:
            if tx.get("isError") == "1":
                continue
            tx_time = datetime.fromtimestamp(int(tx["timeStamp"]), timezone.utc)
            time_diff = (current_time - tx_time).total_seconds()
            
            if time_diff <= INTERVAL_SECONDS:
                eth_value = int(tx["value"]) / 10**18
                if eth_value >= WHALE_THRESHOLD_ETH:
                    if tx["to"].lower() == TARGET_ADDRESS.lower():
                        total_inflow_eth += eth_value
                    elif tx["from"].lower() == TARGET_ADDRESS.lower():
                        total_outflow_eth += eth_value

        # 現在のベース価格を取得
        current_eth_price = get_binance_eth_price()
        
        # 予測ロジック
        if total_inflow_eth == 0 and total_outflow_eth == 0:
            current_prediction = "FLAT"
            pred_text = "➡️ 横ばい予測 (大口の動きなし)"
        elif total_inflow_eth > total_outflow_eth:
            current_prediction = "DOWN"
            pred_text = f"📉 下落予測 (入金超過: {total_inflow_eth - total_outflow_eth:.2f} ETH)"
        else:
            current_prediction = "UP"
            pred_text = f"📈 上昇予測 (出金超過: {total_outflow_eth - total_inflow_eth:.2f} ETH)"

        # ログへの記録
        write_log(f"[{time_str}] 新しい推測を提示")
        write_log(f"現在の価格: ${current_eth_price:.2f} | 5分間の大口入金: {total_inflow_eth:.2f} ETH / 出金: {total_outflow_eth:.2f} ETH")
        write_log(f"🔮 今回の推測: {pred_text}")
        write_log(f"--------------------------------------------------\n")

        # 今回の予測を次回の答え合わせ用に保存
        previous_prediction = current_prediction
        prediction_price = current_eth_price
        prediction_time = time_str

        # 5分間待機してループ
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    analyze_and_backtest()
