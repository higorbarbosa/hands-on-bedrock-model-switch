# Hands-on | Switching Amazon Bedrock models with AWS AppConfig and AWS Lambda

[Português (Brasil)](README.pt-BR.md) · **ModelSwitch** · AIP-C01 · Skill 1.2.2

When a team tries a new language model, the first experiment usually happens in a playground. The next question is how to try that model in the application customers actually use.

If the model ID lives in the source file, even a small experiment requires releasing new code. With **AWS AppConfig**, you can version that choice separately and decide when an environment should receive it.

We'll follow one request through three Amazon Nova models, deliberately try a bad setting and restore the original choice. You can complete the entire exercise in the AWS console.

## Meet ModelSwitch

A catalog editor needs a short product description in English. For the Coast bottle, the editor supplies the capacity, material, finish and cap type. **ModelSwitch** is a small Python function that turns those facts into a draft for review. The Lambda **Test** tab acts as the editor's form.

Read the copy as an editor would. Did the model mention the cap? Did it promise a leakproof seal without evidence? Then check which model wrote it.

## Architecture

![Two ways to choose a model](architecture/1-en.png)

*Two ways to choose a model*

In the top path, **1** Lambda always calls **2** Micro. We'll build the lower path. **3** AppConfig supplies the ID, **4** Lambda reads it and **5** Bedrock runs one selected model per request.

![What happens when you choose Test](architecture/2-en.png)

*What happens when you choose Test*

**1** Development holds the deployed version of Model. **2** The AppConfig extension runs beside Python and serves cached JSON on localhost port 2772. **3** Python passes the ID and generation settings to Bedrock Converse. **4** CloudWatch Logs records the model, token counts, latency and a short hash of the Python file.

<details>
<summary>Request flow · Fluxo da requisição</summary>

```mermaid
flowchart LR
  A[AppConfig] --> B[Local agent]
  B --> C[Lambda]
  C --> D[Bedrock Converse]
  C --> E[CloudWatch Logs]
```

</details>

## Prerequisites

- An AWS account with access to **US East (N. Virginia)**, `us-east-1`, and Nova Micro, Lite and Pro.
- Permissions to manage the lab's AppConfig resources, Lambda function, execution role and policies, pass that role to Lambda and manage its log group. Use an isolated sandbox.
- Allow for inference, configuration retrieval, Lambda and logs charges. Keep the test small and complete cleanup. No local tools are required.

## Explore the project

Open each file on GitHub and use **Copy raw file** when prompted. You can leave the repository open beside the console.

- 📂 **config/** · 📄 [schema.json](config/schema.json) defines the rules for [Micro](config/micro.json), [Lite](config/lite.json), [Pro](config/pro.json) and the [negative test](config/invalid.json).
- 📂 **code/** · 📄 [lambda_function.py](code/lambda_function.py) runs the request, [policy.json](code/policy.json) limits access and [event.json](code/event.json) keeps the product facts constant.
- 📂 **architecture/** · Three diagrams in both languages.

☁️ You'll create an AppConfig application, environment, hosted profile and deployment strategy, then a Lambda function with a layer and an IAM execution role. Lambda writes logs on first use. The Nova models are already managed by Bedrock.

## Walkthrough

### 1. Set up a test environment

Open **AWS AppConfig → Applications → Create application**. Use the exact names below because they form the path Python reads. If ModelSwitch already exists, use a different sandbox.

![Start from the AppConfig applications list](images/infra-console-01.png)

*Start from the AppConfig applications list*

Enter **ModelSwitch** and choose **Create application**. This groups the configuration for the catalog.

![Name the application ModelSwitch](images/infra-console-02.png)

*Name the application ModelSwitch*

Copy the **Application ID** for the IAM policy. Switch to **Environments** and choose **Create environment**.

![Application details and environment tab](images/infra-console-03.png)

*Application details and environment tab*

Name it **Development**. Leave monitors empty for this manual exercise. Create the environment and note its ID from the details or the URL after `environments/`.

![Development isolates the lab deployment target](images/infra-console-04.png)

*Development isolates the lab deployment target*

### 2. Define the configuration and its limits

Return to **ModelSwitch → Configuration Profiles and Feature Flags → Create configuration**. Choose **Freeform** to store all three settings in one JSON document.

![Freeform accepts a custom document](images/infra-console-05.png)

*Freeform accepts a custom document*

Name the profile **Model**. It identifies the settings even when their values change.

![Model is the profile name](images/infra-console-06.png)

*Model is the profile name*

Select **AWS AppConfig hosted configuration store**. AppConfig will keep the versions for us.

![Hosted storage keeps the history in AppConfig](images/infra-console-07.png)

*Hosted storage keeps the history in AppConfig*

Choose **JSON** and paste [micro.json](config/micro.json). Temperature 0.3 limits randomness but results can still vary. The 300-token ceiling limits output length. The request itself asks for fewer than 30 words.

![Starting values for Nova Micro](images/infra-console-08.png)

*Starting values for Nova Micro*

Choose **Add validator → JSON** and paste [schema.json](config/schema.json) into the second editor. The schema accepts three IDs, temperatures from 0 to 1 and 1–300 output tokens.

![JSON Schema defines the allowed ranges](images/infra-console-09.png)

*JSON Schema defines the allowed ranges*

Choose **Next**. Check the model and validator separately, then **Save and continue to deploy**.

![Review the profile and its first version](images/infra-console-10.png)

*Review the profile and its first version*

### 3. Deploy Micro

Choose **Create deployment strategy**. Name it **ModelSwitchInstant**, use **Linear**, **100%**, **0 minutes** for deployment and **0 minutes** for bake time. This sends the change to everyone at once and skips the observation period. Reserve it for this sandbox.

![Immediate rollout settings for a single test consumer](images/infra-console-11.png)

*Immediate rollout settings for a single test consumer*

Create the strategy. Select **Development**, version **1** and **ModelSwitchInstant**, then choose **Start deployment**.

![Confirm the target environment and version](images/infra-console-12.png)

*Confirm the target environment and version*

Wait for **Complete**. Saving a version gives it a number. Deployment makes it available to the environment.

![The first deployment completed](images/infra-create-13.png)

*The first deployment completed*

Open **Model** and record the **Configuration profile ID** above the tabs. You'll need all three IDs in step 5.

![Profile ID and hosted configuration](images/infra-create-14.png)

*Profile ID and hosted configuration*

### 4. Connect Lambda to AppConfig

In **Lambda**, choose **Create an Event Function** or **Create function**. We'll invoke it directly from the console.

![The event function needs no public endpoint](images/infra-create-15.png)

*The event function needs no public endpoint*

Choose **Author from scratch**, **ModelSwitch**, **Python 3.13** and **x86_64**. Let Lambda create a new execution role with basic logging permissions. Choose **Create Event Function**.

![Python runtime for the catalog function](images/infra-create-16.png)

*Python runtime for the catalog function*

Under **Code**, replace all of `lambda_function.py` with [this file](code/lambda_function.py) and choose **Deploy**. Find `json.load(response)` and `runtime.converse`. The first reads the local configuration. The second uses its model ID. Keep the code unchanged for the rest of the lab.

![The handler reads the configuration on each invocation](images/infra-create-17.png)

*The handler reads the configuration on each invocation*

Scroll to **Layers → Edit → Add a layer → Specify an ARN**. Paste the following ARN and choose **Verify**. This is AWS's public layer for this region and architecture. Check the [regional list](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions-versions.html) if the version changes.

```text
arn:aws:lambda:us-east-1:027255383542:layer:AWS-AppConfig-Extension:329
```

![Verify the regional extension before adding it](images/infra-create-18.png)

*Verify the regional extension before adding it*

Choose **Add**, then **Save**. Without the extension, the Python request to localhost has no listener.

![Check the layer version and save](images/infra-create-19.png)

*Check the layer version and save*

Under **Configuration → General configuration → Edit**, change **Timeout** from 3 to **30 seconds** and save. This leaves room for the initial configuration fetch and inference.

![Set zero minutes and thirty seconds](images/infra-create-20.png)

*Set zero minutes and thirty seconds*

### 5. Grant access to one profile and three models

Under **Configuration → Permissions**, open the **Role name** link. Keep the role name for cleanup.

![The execution role belongs to this Lambda function](images/infra-verify-21.png)

*The execution role belongs to this Lambda function*

In IAM choose **Add permissions → Create inline policy → JSON**. Paste [policy.json](code/policy.json). Replace `ACCOUNT_ID` with your 12-digit AWS account number and `APP_ID`, `ENV_ID`, `PROFILE_ID` with the IDs you recorded. Leave the two colons before `foundation-model` intact.

![The first statement allows configuration retrieval and the second allows inference](images/infra-cleanup-39.png)

*The first statement allows configuration retrieval and the second allows inference*

Choose **Next**, name it **ModelSwitchReadInvoke** and choose **Create policy**. The extension uses the role to start a session and get updates. Converse requires `bedrock:InvokeModel`.

![Review the two services before creating the policy](images/infra-verify-22.png)

*Review the two services before creating the policy*

### 6. Establish a baseline

Open **Lambda → ModelSwitch → Test**. Replace the sample **Event JSON** with [event.json](code/event.json). Choose **Test** and expand **Details**. You can run it without saving an event.

![Use the same product facts throughout the experiment](images/infra-verify-23.png)

*Use the same product facts throughout the experiment*

Look for `amazon.nova-micro-v1:0`. Record `source`, a fingerprint of the Python file. Line endings may change your value. What matters is that it stays the same across runs.

![Micro returned a description using 19 output tokens in this run](images/infra-verify-24.png)

*Micro returned a description using 19 output tokens in this run*

> **HTTP 403?** Open the execution log. Compare the resource in the denial with the IAM policy character by character. An extra character in our profile ID caused this exact issue. Allow time for IAM changes to propagate before retrying.

### 7. Switch models without deploying code

![Deployment sequence and a rejected setting](architecture/3-en.png)

*Deployment sequence and a rejected setting*

We started with **1** Micro. Next we'll deploy **2** Lite and **3** Pro. After testing the validator we'll **4** restore Micro. Keep Lambda open in another tab.

In **AppConfig → ModelSwitch → Model → Create version**, replace the JSON with [lite.json](config/lite.json). Choose **Create hosted configuration version**.

![Only modelId changes for Lite](images/infra-verify-25.png)

*Only modelId changes for Lite*

Choose **Start deployment**, select version **2**, **Development** and **ModelSwitchInstant**. Compare the two columns, then confirm **Start deployment**.

![Compare the deployed and proposed values](images/infra-verify-26.png)

*Compare the deployed and proposed values*

Once **Complete**, repeat the Lambda test. The [extension](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions-config.html) checks for changes on invocation with a default polling interval of 45 seconds. A warm environment may serve the previous value while refreshing. If so, wait for the interval and test again.

![Lite answered with the same source fingerprint](images/infra-verify-27.png)

*Lite answered with the same source fingerprint*

Repeat **Create version** with [pro.json](config/pro.json). Check that `temperature` is still 0.3 and `maxTokens` is 300.

![Configuration for Nova Pro](images/infra-verify-28.png)

*Configuration for Nova Pro*

Deploy version **3** to the same environment. Reuse the same event after deployment.

![Review the transition from Lite to Pro](images/infra-verify-29.png)

*Review the transition from Lite to Pro*

We saw Lite once more during the refresh. If you see Pro immediately, continue.

![A cached response still identifies Lite as the model used](images/infra-verify-31.png)

*A cached response still identifies Lite as the model used*

Check **Details → Log output** on the next invocation. Our Pro result omitted the cap. A shorter answer can also leave out a useful fact.

![The Pro log shows 39 input tokens and 14 output tokens](images/infra-verify-32.png)

*The Pro log shows 39 input tokens and 14 output tokens*

### 8. Test the validator and restore Micro

Create version **4** with [invalid.json](config/invalid.json). Inspect the last field. What would happen if the model could generate zero tokens?

![The deliberately invalid output limit](images/infra-verify-30.png)

*The deliberately invalid output limit*

Try **Start deployment** with version 4. The console can store this document. On deployment the validator rejects it with `minimum: 1, found: 0` at `/maxTokens`. If it succeeds, check the validator before invoking Lambda.

Cancel the failed attempt. Select **Start deployment** again and explicitly choose hosted version **1**. Check that the right side shows Micro and 300 tokens. Confirm.

![Manual restoration from Pro to Micro](images/infra-verify-33.png)

*Manual restoration from Pro to Micro*

Open **Development → Deployments**. The fourth successful deployment points to configuration version 1. We repeated the exercise for screenshots, so later captures may show higher deployment numbers.

![Deployment numbers and configuration versions are independent](images/infra-verify-34.png)

*Deployment numbers and configuration versions are independent*

Run the same test again. Our first request still reached Pro while the extension fetched the change.

![Pro during the cache refresh](images/infra-verify-35.png)

*Pro during the cache refresh*

Repeat until the log identifies Micro. Compare `source` with step 6.

![Micro is active again with the same Python code](images/infra-verify-36.png)

*Micro is active again with the same Python code*

### 9. Read the evidence

In **Lambda → Monitor → View CloudWatch logs**, open the latest log stream in `/aws/lambda/ModelSwitch`. Paste your own `source` value into **Filter events** and press Enter.

![Filtered measurements across the test runs](images/infra-verify-37.png)

*Filtered measurements across the test runs*

| Model | Input tokens | Output tokens | Bedrock latency |
|---|---:|---:|---:|
| Micro | 39 | 19 | 246 ms |
| Lite | 39 | 21 | 291 ms |
| Pro | 39 | 14 | 394 ms |
| Micro (restored) | 39 | 18 | 249 ms |

These are individual calls selected from two rounds. Bedrock latency excludes the rest of the Lambda invocation. To pick a model for the store, repeat across products and score factual accuracy, missing details, latency and cost.

### 10. Clean up

In **Lambda → ModelSwitch → Actions → Delete function**, type `confirm` and choose **Delete**. Keep the role name handy.

![Lambda confirms deletion of ModelSwitch](images/infra-cleanup-40.png)

*Lambda confirms deletion of ModelSwitch*

In **CloudWatch → Log groups**, open `/aws/lambda/ModelSwitch` and choose **Actions → Delete log group**.

![Confirm the exact group name](images/infra-cleanup-41.png)

*Confirm the exact group name*

In **IAM → Roles**, record the exact generated `AWSLambdaBasicExecutionRole-…` policy name. Delete only the dedicated role. Its inline policy goes with it. In **IAM → Policies**, delete the generated customer-managed policy only after confirming zero attachments and zero permissions boundaries. Leave shared policies untouched.

In **AppConfig → ModelSwitch → Environments**, open **Development** and choose **Delete**.

![Remove the environment before the application](images/infra-cleanup-42.png)

*Remove the environment before the application*

Open **Model** and use **Delete version** for 4, 3, 2 and 1. Once the list is empty, choose **Actions → Delete configuration profile**.

![Delete each hosted version, including the rejected one](images/infra-cleanup-43.png)

*Delete each hosted version, including the rejected one*

Return to **ModelSwitch → Delete application**. Verify that ModelSwitch disappears.

![The application has been removed](images/infra-cleanup-44.png)

*The application has been removed*

Finally, open **Deployment strategies**. Select only **ModelSwitchInstant** and choose **Delete**.

![The custom strategy has a separate lifecycle](images/infra-cleanup-45.png)

*The custom strategy has a separate lifecycle*

Check that the custom strategy has disappeared. The public AWS layer and the managed Nova models require no deletion.

![The built-in strategies remain available](images/infra-cleanup-46.png)

*The built-in strategies remain available*

## Exam tips

- For a model choice that changes by environment, externalize the ID. Check model availability, API compatibility and IAM before adding a new ID.
- JSON Schema checks values. For automatic rollback in production, plan a gradual rollout and configure CloudWatch alarms on the environment.

## Summary and conclusion

The catalog team can now test another approved model by deploying a configuration. The unchanged fingerprint tells us the Python file stayed the same. The log tells us which model actually handled a request, even during a cache refresh.

The most useful review is still the product description itself. Pro omitted the cap and one Micro response called it secure. Before switching the whole catalog, decide which facts must appear and which claims require evidence.

[AppConfig and Lambda](https://docs.aws.amazon.com/appconfig/latest/userguide/appconfig-integration-lambda-extensions.html) · [Converse](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html) · [AWS AppConfig pricing](https://aws.amazon.com/systems-manager/pricing/) · [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
