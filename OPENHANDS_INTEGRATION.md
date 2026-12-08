# دمج OpenHands مع ZEROONE

تم وضع نسخة shallow من المستودع الرسمي داخل:

`vendor/software-agent-sdk`

المصدر: https://github.com/OpenHands/software-agent-sdk

## البنية التي تمت دراستها

- `openhands-sdk/`: القلب؛ `Agent` و`LLM` و`Conversation` و`Workspace` وEvents وسياسات الأمان.
- `openhands-tools/`: أدوات جاهزة مثل Terminal وFile Editor وTask Tracker.
- `openhands-workspace/`: Workspaces محلية أو بعيدة/معزولة.
- `openhands-agent-server/`: REST/WebSocket للتنفيذ البعيد.
- `examples/`: أمثلة تشغيل مستقلة، MCP، persistence، delegation وworkflows.
- `clients/typescript/`: عميل TypeScript للاتصال بالخادم.

## قرار الدمج

لا يتم استبدال وكلاء ZEROONE الحاليين. التخطيط والـAssignment والـboundaries تبقى مملوكة لـZEROONE. OpenHands يستخدم اختيارياً كمحرك تنفيذ تقني داخل دور `developer` فقط، وبعد أن يحدد المدير التكليف حتمياً.

المحول موجود في `integrations/openhands_bridge.py`. هو لا يعمل تلقائياً ولا يُستورد أثناء تشغيل API العادي. هذا يمنع إضافة تبعيات كبيرة أو تشغيل Terminal/File Editor داخل جهاز المستخدم دون طلب صريح.

## متطلبات OpenHands

نسخة SDK الحالية تتطلب Python 3.12 أو أحدث. استخدم بيئة Python منفصلة عن بيئة ZEROONE إذا كان ZEROONE يعمل على Python 3.10/3.11.

```powershell
py -3.12 -m venv .venv-openhands
.\.venv-openhands\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-openhands.txt
```

ثم عرّف الإعدادات في PowerShell:

```powershell
$env:OPENHANDS_MODEL="openhands/claude-sonnet-4-5-20250929"
$env:OPENHANDS_LLM_API_KEY="ضع-المفتاح-هنا"
$env:ZEROONE_OPENHANDS_WORKSPACE="A:\zeroone_workspace"
```

لم يتم تفعيل OpenHands داخل `api/app.py` بعد. الخطوة التالية الآمنة هي إضافة Endpoint إداري محمي لتشغيل محول المطور بعد مراجعة بشرية، مع سجل boundary وsandbox/Docker قبل السماح بتعديل ملفات المشروع.

## حدود الأمان الحالية

المحول يتحقق من وجود Assignment ويذكر للمحرك أنه لا يملك قرار التصميم النهائي، لكنه لا يُعد بديلاً عن sandbox أو صلاحيات نظام الملفات. لا تشغله على مجلد المشروع الحقيقي قبل إضافة Workspace معزول وEndpoint محمي.
