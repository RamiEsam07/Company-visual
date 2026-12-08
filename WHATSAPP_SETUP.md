# إعداد تقارير ZEROONE عبر Meta WhatsApp Cloud API

بعد اكتمال المهمة أو رفضها، يحاول ZEROONE إرسال تقرير نصي إلى رقم `ZEROONE_WHATSAPP_TO` إذا كانت إعدادات Meta موجودة. يسجل النجاح كـ `whatsapp_report_sent` والفشل كـ `whatsapp_report_failed`.

## إعدادات PowerShell

لا تضع القيم في ملفات المشروع ولا ترسلها في المحادثة:

```powershell
$env:ZEROONE_WHATSAPP_TOKEN="رمز الوصول الدائم من Meta"
$env:ZEROONE_WHATSAPP_PHONE_NUMBER_ID="معرّف رقم WhatsApp Business"
$env:ZEROONE_WHATSAPP_TO="رقمك بصيغة دولية بدون + أو مسافات"
$env:ZEROONE_WHATSAPP_GRAPH_VERSION="v26.0"
```

شغّل ZEROONE من نفس نافذة PowerShell:

```powershell
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000
```

## نافذة خدمة العملاء والقوالب

رسائل `text` الحرة تعمل داخل نافذة خدمة العملاء التي تفتح عندما يرسل المستخدم رسالة إلى رقم WhatsApp Business، وتستمر 24 ساعة. للإرسال التلقائي بعد ذلك، يجب إنشاء قالب Utility معتمد في WhatsApp Manager. هذا شرط من Meta، وليس قيداً خاصاً بـ ZEROONE.

بعد اعتماد قالب يحتوي متغيراً واحداً في نصه، مثل `{{1}}`، عرّف:

```powershell
$env:ZEROONE_WHATSAPP_TEMPLATE_NAME="zeroone_task_report"
$env:ZEROONE_WHATSAPP_TEMPLATE_LANGUAGE="ar"
```

عند وجود `ZEROONE_WHATSAPP_TEMPLATE_NAME` يستخدم ZEROONE رسالة `template` بدلاً من `text`.

## اختبار الإرسال

1. ابدأ برسالة من رقمك إلى رقم WhatsApp Business لفتح نافذة الخدمة، أو استخدم قالباً معتمداً.
2. عرّف متغيرات البيئة في نفس نافذة PowerShell.
3. شغّل الخادم.
4. أنشئ مهمة من `/docs` أو عبر API.
5. بعد الحالة `done` أو `rejected` راجع سجل المهمة؛ يجب ظهور `whatsapp_report_sent` إذا قبلت Meta الطلب.

قبول Meta للطلب لا يضمن التسليم النهائي؛ حالة التسليم النهائية تأتي من Webhooks الخاصة بـ WhatsApp. كما يجب أن يكون المستلم قد وافق على استقبال الرسائل من النشاط التجاري.

المصدر الرسمي: https://developers.facebook.com/docs/whatsapp/cloud-api/guides/send-messages
