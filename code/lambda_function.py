"""ModelSwitch: read the active configuration on every invocation."""
import hashlib
import json
import urllib.request
from pathlib import Path

import boto3

runtime = boto3.client("bedrock-runtime")
url = ("http://localhost:2772/applications/ModelSwitch/"
       "environments/Development/configurations/Model")
fingerprint = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def lambda_handler(event, context):
    with urllib.request.urlopen(url, timeout=5) as response:
        config = json.load(response)
    result = runtime.converse(
        modelId=config["modelId"],
        messages=[{"role": "user", "content": [{"text": event["prompt"]}]}],
        inferenceConfig={"temperature": config["temperature"],
                         "maxTokens": config["maxTokens"]},
    )
    metrics = {"modelId": config["modelId"], "source": fingerprint,
               "input": result["usage"]["inputTokens"],
               "output": result["usage"]["outputTokens"],
               "latencyMs": result["metrics"]["latencyMs"]}
    print(json.dumps(metrics))
    return {**metrics, "description": result["output"]["message"]["content"][0]["text"]}
