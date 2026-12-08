// خادم محاكى داخل المتصفح: نفس منطق التكليف في core/planning.py، يستبدل /company/state و/tasks و/ws/live.
(() => {
  const EMP = __EMPLOYEES__, DEPS = __DEPARTMENTS__;
  const STEP = Number(new URLSearchParams(location.search).get('step') || 6) * 1000;
  const NAMES = { manager: 'ليلى أحمد', developer: 'عمر حسن', designer: 'سارة النور', marketer: 'ياسين علي', qa_reviewer: 'نور محمد' };
  const HINTS = [
    ['designer', ['تصميم', 'واجهة', 'شعار', 'هوية', 'ألوان', 'design']],
    ['marketer', ['تسويق', 'إعلان', 'محتوى', 'حملة', 'سوشال', 'marketing']],
    ['developer', ['كود', 'برمجة', 'تطوير', 'باغ', 'api', 'موقع', 'تطبيق']],
  ];
  const NEEDS = ['موقع', 'تطبيق', 'واجهة تفاعلية', 'صفحة', 'website', 'app'];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const tasks = [], sockets = new Set();

  function emit(task, actor, kind, message, extra = {}) {
    const at = new Date().toISOString();
    task.history.push({ at, actor, kind, message, payload: extra });
    const ev = { at, actor, actor_name: NAMES[actor], kind, message, task_id: task.id, task_title: task.title, ...extra };
    sockets.forEach((s) => s.onmessage && s.onmessage({ data: JSON.stringify(ev) }));
  }
  const hits = (text, list) => list.filter((k) => text.includes(k));

  function buildPlan(task) {
    const text = `${task.title} ${task.brief}`.toLowerCase();
    let primary = 'developer', matched = [], source = 'default';
    for (const [role, list] of HINTS) { const m = hits(text, list); if (m.length) { primary = role; matched = m; source = 'keyword_rules'; break; } }
    const t = task.title, plan = [];
    const add = (role, objective, deliverable, reason, src) => plan.push({ role, order: plan.length + 1, objective, deliverable, reason, source: src, status: 'pending' });
    const why = source === 'keyword_rules' ? 'طابقت كلمات الطلب اختصاصها: ' + matched.join('، ') : 'لا توجد كلمات تصنيف واضحة، فيُسند الطلب افتراضيًا إلى المهندس';
    let afterDesign = false;
    if (primary === 'designer') {
      add('designer', `تصميم الجانب البصري (الهوية والتخطيط والألوان) للمهمة «${t}»`, 'مسودة تصميمية مع شرح قراراتها', why, source);
      const dev = hits(text, NEEDS);
      if (dev.length) { afterDesign = true; add('developer', `تنفيذ التصميم المسلَّم من المصممة تقنيًا للمهمة «${t}»`, 'مسودة تنفيذ تقنية مع توثيق الافتراضات', 'الطلب يحتاج تنفيذًا تقنيًا بعد التصميم: ' + dev.join('، '), 'workflow'); }
    } else if (primary === 'marketer') add('marketer', `صياغة الرسالة والجمهور المستهدف والمحتوى للمهمة «${t}»`, 'مسودة تسويقية مرتبطة بهدف الحملة', why, source);
    else add('developer', `تنفيذ الجانب التقني للمهمة «${t}»`, 'مسودة تقنية مع توثيق الافتراضات', why, source);
    add('qa_reviewer', `مراجعة مخرجات الفريق مقابل ما طلبه العميل في «${t}»` + (afterDesign ? ' بعد التصميم والتنفيذ' : ''), 'قرار قبول أو رفض مع السبب', 'كل مهمة تمر بمراجعة الجودة قبل الإغلاق', 'workflow');
    return plan;
  }

  async function run(task) {
    task.status = 'in_progress'; task.assigned_to = 'manager';
    emit(task, 'manager', 'started', 'استلمت الطلب، جاري تحديد المسؤول المناسب');
    await sleep(STEP / 2);
    task.plan = buildPlan(task);
    const team = task.plan.map((a) => `${a.order}) ${NAMES[a.role]}`).join('، ');
    emit(task, 'manager', 'plan_created', `وزّعت المهمة على ${task.plan.length} موظفين بالترتيب: ${team}`, { plan: task.plan });
    emit(task, 'manager', 'handoff', 'تم الإسناد حسب الخطة');
    for (const a of task.plan) {
      task.assigned_to = a.role; task.status = 'in_progress'; a.status = 'active';
      emit(task, a.role, 'started', a.role === 'qa_reviewer' ? 'بدأت مراجعة المخرجات قبل الإغلاق' : 'استلمت تكليفي وبدأت العمل', { assignment: { ...a } });
      await sleep(STEP);
      a.status = 'done';
      if (a.role === 'qa_reviewer') { task.status = 'done'; task.assigned_to = null; emit(task, a.role, 'approved', 'معتمد: المخرجات مطابقة للطلب'); }
      else emit(task, a.role, 'handoff', 'سلّمت مخرجي للخطوة التالية');
      await sleep(600);
    }
  }

  function state() {
    const employees = EMP.map((e) => {
      const task = tasks.find((t) => t.status === 'in_progress' && t.assigned_to === e.role);
      const a = task && task.plan.find((p) => p.role === e.role && p.status === 'active');
      return { ...e, status: task ? 'working' : 'available', task_id: task ? task.id : null,
        current_task: task ? task.title : (e.id === 'ceo' ? 'لا توجد مهمة وكيل مخصصة' : 'مستعد لاستلام مهمة'),
        assignment: a || null, queued_tasks: 0, activity: a ? a.objective : (task ? 'تنفيذ مهمة قيد المعالجة' : 'متاح في القسم'), real_execution: false };
    });
    const active = tasks.filter((t) => t.status === 'in_progress').length;
    return { company: { name: 'ZEROONE', mode: 'browser_preview', truth_source: 'preview' }, departments: DEPS, employees,
      metrics: { employees: employees.length, active_tasks: active, completed_tasks: tasks.filter((t) => t.status === 'done').length, attention: 0 }, tasks: tasks.slice(-12) };
  }

  const json = (data) => new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } });
  const realFetch = window.fetch.bind(window);
  window.fetch = async (url, opts = {}) => {
    const path = String(url);
    if (path.startsWith('/company/state')) return json(state());
    if (path === '/tasks' && opts.method === 'POST') {
      const body = JSON.parse(opts.body);
      const task = { id: 'p' + (tasks.length + 1), title: body.title, brief: body.brief, status: 'pending', assigned_to: null, plan: [], history: [] };
      tasks.push(task); run(task);
      return json({ id: task.id, plan: [] });
    }
    return realFetch(url, opts);
  };
  window.WebSocket = class {
    static OPEN = 1; static CONNECTING = 0;
    constructor() { this.readyState = 1; sockets.add(this); setTimeout(() => this.onopen && this.onopen(), 0); }
    close() { sockets.delete(this); }
  };
  // مهمة تجريبية تلقائية ليتحرك الفريق فور فتح الصفحة
  if (!new URLSearchParams(location.search).has('idle')) setTimeout(() => window.fetch('/tasks', { method: 'POST', body: JSON.stringify({ title: 'تصميم موقع جديد', brief: 'واجهة تفاعلية لمنتج جديد' }) }), 2500);
})();
