# HarmonyOS ArkTS 语法限制与 Native 库调用指南

本文档基于当前项目 `saytotype`（HarmonyOS NEXT, API 24）编写，涵盖三大部分：
1. ArkTS 相比 TypeScript/JavaScript 的语法限制
2. 从 TS/JS 到 ArkTS 的编程思想转变案例
3. 当前项目中如何调用 Native C/C++ 库

---

## 第一部分：ArkTS 相比 TS/JS 的语法限制

ArkTS 是 HarmonyOS 应用的官方开发语言，基于 TypeScript 扩展而来，但做了大量限制和改造。
其核心设计目标是：**通过编译期约束，强制写出类型安全、可 AOT（Ahead-of-Time）编译优化的代码**。
这意味着很多 TS 中"灵活但低效"的写法在 ArkTS 中都被禁止。

### 1. 类型系统严格化

| 特性 | TypeScript | ArkTS |
|------|-----------|-------|
| `any` 类型 | 支持 | **完全禁用** |
| `unknown` 类型 | 支持 | **完全禁用** |
| 隐式 any | 允许 | **不允许** |
| 动态类型推断 | 宽松 | **强制静态类型** |
| 结构类型系统（Structural Typing） | 支持 | **受限** |

**禁用 `any` 和 `unknown`：**

```typescript
// ❌ ArkTS 中禁止
let data: any = { name: "test" };
let result: unknown = fetchData();

// ✅ ArkTS 必须使用明确类型
interface UserInfo { name: string; age: number }
let data: UserInfo = { name: "test", age: 25 };

// ✅ 不确定类型时，用联合类型代替 any/unknown
let result: string | number | boolean = fetchData();

// ✅ 用泛型代替 any
function identity<T>(value: T): T { return value; }
```

**工具类型（Utility Types）限制：**

ArkTS 仅支持以下 4 个内置工具类型，TS 中常用的其他工具类型均不可用：

| 工具类型 | ArkTS 支持 |
|---------|-----------|
| `Partial<T>` | ✅ |
| `Required<T>` | ✅ |
| `Readonly<T>` | ✅ |
| `Record<K, V>` | ✅ |
| `Pick<T, K>` | ❌ 不支持 |
| `Omit<T, K>` | ❌ 不支持 |
| `Exclude<T, U>` | ❌ 不支持 |
| `Extract<T, U>` | ❌ 不支持 |
| `ReturnType<T>` | ❌ 不支持 |
| `Parameters<T>` | ❌ 不支持 |
| `Awaited<T>` | ❌ 不支持 |

```typescript
// ❌ ArkTS 不支持 Pick/Omit
type UserBasic = Pick<User, 'name' | 'age'>;

// ✅ 手动定义替代
interface UserBasic { name: string; age: number }
```

**对象字面量必须有显式类型（极其重要的日常限制）：**

ArkTS 禁止使用内联匿名对象类型（`{ xx: number, yy: string }`），所有对象字面量必须对应一个显式声明的 `interface` 或 `class`。

```typescript
// ❌ 禁止内联匿名对象类型作为函数参数或返回值
function getUser(): { name: string, age: number } {  // 编译错误
  return { name: "Tom", age: 25 };
}

function printUser(user: { name: string, age: number }) {  // 编译错误
  console.log(user.name);
}

// ✅ 必须用 interface 或 class 显式声明
interface UserInfo {
  name: string;
  age: number;
}

function getUser(): UserInfo {
  let user: UserInfo = { name: "Tom", age: 25 };
  return user;
}

function printUser(user: UserInfo) {
  console.log(user.name);
}
```

```typescript
// ❌ 对象字面量没有显式类型
let config = { host: "localhost", port: 3000, debug: true };  // 编译错误

// ✅ 方案一：定义 interface
interface AppConfig {
  host: string;
  port: number;
  debug: boolean;
}
let config: AppConfig = { host: "localhost", port: 3000, debug: true };

// ✅ 方案二：定义 class
class AppConfig {
  host: string = "";
  port: number = 0;
  debug: boolean = false;
}
let config: AppConfig = new AppConfig();
config.host = "localhost";
config.port = 3000;
config.debug = true;

// ✅ 方案三：简单 key-value 用 Record
let config: Record<string, string | number | boolean> = {
  host: "localhost",
  port: 3000,
  debug: true
};
```

```typescript
// ❌ 回调参数中的匿名对象类型
button.onClick((event: { x: number, y: number }) => { ... });  // 编译错误

// ✅ 定义接口
interface ClickPosition { x: number; y: number }
button.onClick((event: ClickPosition) => { ... });
```

```typescript
// ❌ 数组中的匿名对象类型
let items: { id: number, label: string }[] = [];  // 编译错误

// ✅ 定义接口
interface ListItem { id: number; label: string }
let items: ListItem[] = [];
```

**`Object` 类型的限制：**

ArkTS 中的 `Object` 不是万能的通用对象，大量 `Object` 静态方法被禁用：

| Object 方法 | ArkTS 支持 | 替代方案 |
|-------------|-----------|---------|
| `Object.assign()` | ❌ 禁用 | 手动逐属性赋值 |
| `Object.defineProperty()` | ❌ 禁用 | 在 class/interface 中预定义 |
| `Object.defineProperties()` | ❌ 禁用 | 同上 |
| `Object.setPrototypeOf()` | ❌ 禁用 | 禁止修改原型 |
| `Object.getOwnPropertyDescriptor()` | ❌ 禁用 | -- |
| `Object.getOwnPropertyNames()` | ❌ 禁用 | -- |
| `Object.freeze()` | ⚠️ 受限 | -- |
| `Object.seal()` | ❌ 禁用 | -- |
| `Object.keys()` | ✅ 可用 | -- |
| `Object.values()` | ✅ 可用 | -- |
| `Object.entries()` | ✅ 可用 | -- |
| `Object.is()` | ✅ 可用 | -- |

```typescript
// ❌ Object.assign 被禁止
let base = { name: "Tom", age: 25 };
let extra = { city: "Beijing" };
let merged = Object.assign({}, base, extra);  // 编译错误

// ✅ 手动合并（最常用）
interface MergedInfo { name: string; age: number; city: string }
let merged: MergedInfo = {
  name: base.name,
  age: base.age,
  city: (extra as Record<string, string>)["city"] as string
};

// ✅ 用 class 封装合并逻辑
class MergedInfo {
  name: string;
  age: number;
  city: string;
  constructor(name: string, age: number, city: string) {
    this.name = name;
    this.age = age;
    this.city = city;
  }
}
let merged = new MergedInfo(base.name, base.age, "Beijing");
```

**匿名类禁止：**

```typescript
// ❌ ArkTS 不支持匿名类
let handler = new class {
  onClick() { console.log("clicked"); }
};

// ✅ 使用显式命名的嵌套类
class ClickHandler {
  onClick() { console.log("clicked"); }
}
let handler = new ClickHandler();
```

**类型断言限制：**

```typescript
// ❌ 不支持 as const
const config = { port: 3000 } as const;  // 编译错误

// ⚠️ as 类型断言有限制，只能向上转型（子→父），不能向下转型
let obj: Animal = dog as Animal;  // ✅ 向上转型可以
let dog: Dog = animal as Dog;     // ❌ 向下转型不允许

// ✅ 非空断言 ! 支持
let el: HTMLElement | null = document.getElementById("app");
el!.style.color = "red";  // ✅ 确认非空时可以使用

// ❌ 不支持确定赋值断言（Definite Assignment Assertion）
class MyClass {
  name!: string;  // ❌ ArkTS 不支持 ! 用于属性声明
}

// ✅ 必须直接赋初值
class MyClass {
  name: string = "";
}
```

**泛型限制：**

```typescript
// ❌ 条件类型使用受限
type IsString<T> = T extends string ? true : false;

// ❌ 模板字面量类型支持有限
type EventName = `on${string}`;

// ✅ 基础泛型正常使用
function first<T>(arr: T[]): T { return arr[0]; }
```

### 2. 动态特性禁用

ArkTS 为提升运行时性能和安全性（AOT 编译优化），禁用了多种动态特性：

| 特性 | 支持情况 |
|------|---------|
| `eval()` | ❌ 禁用 |
| `new Function()` | ❌ 禁用 |
| 动态属性访问 `obj[key]` | ⚠️ 受限（需使用 `Record<string, T>` 等明确类型） |
| 修改 `prototype` | ❌ 禁用 |
| `with` 语句 | ❌ 禁用 |
| `new.target` | ❌ 禁用 |
| 字符串拼接的 `setTimeout/setInterval` | ❌ 禁用 |

**运行时对象布局不可变（极其重要）：**

ArkTS 要求对象在创建后结构不能改变——不能添加新属性，不能删除已有属性。

```typescript
class Point {
  x: number = 0;
  y: number = 0;
}
let p = new Point();

// ❌ 运行时不能添加新属性（即使 TS 中用 any 可以绕过，ArkTS 中也不行）
(p as any).z = 10;  // 编译错误 + 运行时错误

// ❌ 不能删除已有属性
delete p.x;  // 编译错误

// ✅ 正确做法：在类/接口中预先定义好所有字段
class Point3D {
  x: number = 0;
  y: number = 0;
  z: number = 0;  // 预定义
}
```

**动态属性访问的正确写法：**

```typescript
// ❌ 直接用字符串索引访问普通对象
let obj = { name: "test", age: 25 };
let val = obj["name"];  // ArkTS 中报错

// ✅ 方案一：使用 Record 类型
let map: Record<string, number> = { width: 100, height: 200 };
let w = map["width"];  // ✅

// ✅ 方案二：使用 Map
let map = new Map<string, string>();
map.set("name", "test");
let val = map.get("name");  // ✅

// ✅ 方案三：用属性名直接访问
let obj: UserInfo = { name: "test", age: 25 };
let name = obj.name;  // ✅
```

### 3. 运算符限制

ArkTS 限制了部分运算符的语义，强制开发者写更明确的代码：

| 运算符 | TS 行为 | ArkTS 限制 |
|--------|---------|-----------|
| `delete` | 可删除对象属性 | ❌ **禁止删除属性** |
| `for...in` | 遍历对象所有可枚举属性 | ❌ **禁止使用** |
| `in` | 检查属性是否在对象中 | ⚠️ 受限 |
| `+`（一元） | 将值转为数字 | ❌ **禁止**（如 `+'5'`） |
| `void` | 返回 undefined | ⚠️ 受限 |
| `typeof` | 返回类型字符串 | ✅ 正常使用 |
| `instanceof` | 检查原型链 | ✅ 正常使用 |
| `...`（展开运算符） | 对象/数组均可展开 | ⚠️ **仅支持数组和函数参数，不支持对象** |

**`for...in` 被禁止：**

```typescript
let obj = { a: 1, b: 2, c: 3 };

// ❌ ArkTS 禁止 for...in
for (let key in obj) {
  console.log(key);
}

// ✅ 方案一：用 Object.keys() + forEach
Object.keys(obj).forEach((key: string) => {
  console.log(key);
});

// ✅ 方案二：用 Map 代替普通对象
let map = new Map<string, number>([["a", 1], ["b", 2], ["c", 3]]);
map.forEach((value, key) => {
  console.log(key, value);
});
```

**展开运算符限制：**

```typescript
// ✅ 数组展开可以
let arr1 = [1, 2, 3];
let arr2 = [...arr1, 4, 5];  // [1, 2, 3, 4, 5]

// ✅ 函数参数展开可以
function sum(a: number, b: number, c: number): number { return a + b + c; }
let nums = [1, 2, 3];
sum(...nums);  // ✅

// ❌ 对象展开不可以
let obj1 = { name: "test" };
let obj2 = { ...obj1, age: 25 };  // 编译错误！

// ✅ 手动合并对象
let obj2: UserInfo = {
  name: obj1.name,
  age: 25
};
```

**一元 `+` 运算符禁止：**

```typescript
// ❌ ArkTS 禁止一元 + 做类型转换
let num = +'5';     // 编译错误
let bool = +true;   // 编译错误

// ✅ 显式转换
let num: number = Number('5');
let num2: number = parseInt('5');
let num3: number = parseFloat('3.14');
```

### 4. 函数相关限制

| 特性 | TypeScript | ArkTS |
|------|-----------|-------|
| 生成器函数 `function*` | ✅ | ❌ 不支持 |
| `arguments` 对象 | ✅ | ❌ 不支持 |
| `yield` 表达式 | ✅ | ❌ 不支持 |
| `#` 私有字段（ES Private） | ✅ | ❌ 不支持（用 `private` 关键字） |
| 剩余参数 `...args` | ✅ | ✅ 支持 |
| 箭头函数 | ✅ | ✅ 支持 |
| 闭包 | ✅ | ✅ 支持（但 this 捕获受限） |

```typescript
// ❌ 生成器函数不支持
function* generateSequence() {
  yield 1;
  yield 2;
  yield 3;
}

// ✅ 用数组或迭代器替代
function getSequence(): number[] {
  return [1, 2, 3];
}

// ❌ arguments 对象不支持
function logArgs() {
  console.log(arguments);  // 编译错误
}

// ✅ 用剩余参数替代
function logArgs(...args: Object[]) {
  console.log(args);
}

// ❌ # 私有字段不支持
class MyClass {
  #secret: number = 42;  // 编译错误
}

// ✅ 用 private 关键字
class MyClass {
  private secret: number = 42;
}
```

### 5. 变量声明限制

```typescript
// ❌ 禁止使用 var（只有 let 和 const）
var x = 10;  // 编译错误

// ✅ 使用 let 或 const
let x: number = 10;
const PI: number = 3.14159;
```

### 6. `this` 使用限制

| 场景 | TypeScript | ArkTS |
|------|-----------|-------|
| 实例方法中的 `this` | ✅ | ✅ |
| 独立函数中的 `this` | ✅ | ❌ |
| 静态方法中的 `this` | ✅ | ❌ |
| 箭头函数捕获外层 `this` | ✅ | ✅ |
| `call`/`apply`/`bind` 改 this | ✅ | ❌ 受限 |

```typescript
// ❌ ArkTS 中独立函数不能用 this
function greet() {
  console.log(this.name); // 编译错误
}

// ❌ 静态方法中不能用 this
class Utils {
  static getValue() {
    return this.someProp; // 编译错误
  }
}

// ❌ 不能用 call/apply/bind 动态改变 this
function show(this: { name: string }) {
  console.log(this.name);
}
show.call({ name: "test" });  // 编译错误

// ✅ 实例方法中正常使用
class MyComponent {
  name: string = "test";
  getName() {
    return this.name; // 正确
  }
}
```

### 7. 解构赋值限制

```typescript
// ✅ 基本数组解构可以
let [a, b] = [1, 2];

// ⚠️ 对象解构需要明确类型
let { name, age }: UserInfo = person;

// ❌ 不能解构赋值给新的变量名（重命名解构受限）
let { name: userName } = person;  // ⚠️ 可能受限

// ❌ 嵌套深层解构可能受限
let { address: { city: { name: cityName } } } = data;  // 受限

// ✅ 逐步解构更安全
let address = data.address;
let city = address.city;
let cityName = city.name;
```

### 8. 模块系统差异

| 特性 | TypeScript | ArkTS |
|------|-----------|-------|
| 文件扩展名 | `.ts` | `.ets`（UI 页面/组件） |
| 默认导出 `export default` | ✅ | ⚠️ 部分场景受限 |
| CommonJS `require()` | ✅ | ❌ 仅支持 ESM |
| 动态 `import()` | ✅ | ⚠️ 有限支持 |
| 装饰器 | 实验性 | 语言核心语法 |
| 通配符导入 `import * as` | ✅ | ⚠️ 模块名中不支持通配符 |
| UMD 模块定义 | ✅ | ❌ 不支持 |

### 9. 标准库 API 限制

ArkTS 禁用了一批与原型操作、动态行为相关的标准库 API：

| API | 支持情况 |
|-----|---------|
| `eval()` | ❌ |
| `new Function()` | ❌ |
| `Object.assign()` | ❌ 禁用，手动逐属性赋值 |
| `Object.defineProperty()` | ❌ |
| `Object.defineProperties()` | ❌ |
| `Object.freeze()` | ⚠️ 受限 |
| `Object.seal()` | ❌ |
| `Object.setPrototypeOf()` | ❌ |
| `Object.getOwnPropertyDescriptor()` | ❌ |
| `Object.getOwnPropertyNames()` | ❌ |
| `Object.keys()` / `values()` / `entries()` | ✅ 可用 |
| `Reflect` 部分 API | ⚠️ 受限 |
| `Proxy` | ❌ 不支持 |
| `WeakRef` | ⚠️ 受限 |
| `Symbol` | ⚠️ 受限 |

```typescript
// ❌ 不能动态定义属性描述符
Object.defineProperty(obj, 'name', {
  enumerable: false,
  writable: false
});

// ❌ Proxy 不支持
let proxy = new Proxy(target, handler);

// ✅ 用 getter/setter 或 @Observed 替代响应式需求
```

### 10. getter/setter 限制

- ArkTS 对 getter/setter 的使用场景有限制
- 不能在 `struct` 组件中使用 getter/setter 来替代 `@State`
- 普通 class 中可以使用，但不能用于触发 UI 更新

```typescript
// ❌ struct 中不能用 getter 替代 @State
@Component
struct Counter {
  _count: number = 0;
  get count(): number { return this._count; }  // ❌ 不能驱动 UI 更新
  set count(v: number) { this._count = v; }

  build() {
    Text(`${this.count}`)  // 不会响应式更新
  }
}

// ✅ 正确使用 @State
@Component
struct Counter {
  @State count: number = 0;

  build() {
    Text(`${this.count}`)
      .onClick(() => { this.count++; })  // 自动刷新 UI
  }
}
```

### 11. 线程模型

- ArkTS 采用严格的线程分离模型
- UI 线程不能被阻塞
- 耗时操作必须放到 Worker 或 TaskPool 中执行
- 不能像 Web JS 那样在单线程中做所有事

```typescript
// ❌ UI 线程中做耗时计算会导致卡顿
@Entry
@Component
struct SlowPage {
  build() {
    Button("计算")
      .onClick(() => {
        // 耗时操作，会阻塞 UI
        for (let i = 0; i < 100000000; i++) { /* ... */ }
      })
  }
}

// ✅ 使用 TaskPool 异步执行
import { taskpool } from '@kit.ArkTS';

@Concurrent
function heavyCompute(n: number): number {
  let sum = 0;
  for (let i = 0; i < n; i++) { sum += i; }
  return sum;
}

// 在 UI 中调用
let task = new taskpool.Task(heavyCompute, 100000000);
taskpool.execute(task).then((result: Object) => {
  // 拿到结果，UI 不会卡顿
});
```

### 12. UI 组件模型：struct + 装饰器

ArkTS 的 UI 开发与 React/Vue 完全不同，使用 `struct` 而非 `class` 来定义组件：

```typescript
@Entry
@Component
struct MyPage {
  @State count: number = 0;      // 响应式状态
  @Prop title: string = "标题";   // 父传子属性

  build() {                        // 必须实现 build()
    Column() {
      Text(this.title)
        .fontSize(20)
        .onClick(() => {
          this.count++;
        })
      Text(`点击了 ${this.count} 次`)
    }
  }
}
```

**核心装饰器：**

| 装饰器 | 作用 | 说明 |
|--------|------|------|
| `@Entry` | 标记页面入口 | 路由目标页面必须加 |
| `@Component` | 标记自定义组件 | 所有 UI 组件都需要 |
| `@State` | 组件内部状态 | 变化自动触发 UI 刷新 |
| `@Prop` | 父→子单向数据传递 | 值拷贝，子修改不影响父 |
| `@Link` | 父↔子双向数据传递 | 引用传递 |
| `@Provide` | 跨层级向下传递 | 配合 `@Consume` 使用 |
| `@Consume` | 接收祖先组件数据 | 配合 `@Provide` 使用 |
| `@Watch` | 监听状态变化 | 类似 Vue 的 watch |
| `@Observed` | 标记可观察类 | 用于嵌套对象的状态管理 |
| `@ObjectLink` | 引用被观察对象 | 配合 `@Observed` 使用 |

---

## 第二部分：编程思想转变案例

从 TS/JS 或其他平台转到 ArkTS 开发，不仅是语法变化，更重要的是**编程思维模式的转变**。

### 案例 1：从命令式 UI 到声明式 UI

**传统思维（Android 命令式）：**
```java
// 手动找到 View，手动更新
TextView tv = findViewById(R.id.text);
Button btn = findViewById(R.id.btn);
btn.setOnClickListener(v -> {
    count++;
    tv.setText("点击了 " + count + " 次");  // 手动操作 DOM/View
});
```

**传统思维（Web JS 命令式）：**
```javascript
// 手动操作 DOM
const text = document.getElementById("text");
const btn = document.getElementById("btn");
btn.addEventListener("click", () => {
  count++;
  text.innerText = `点击了 ${count} 次`;  // 手动操作 DOM
});
```

**ArkTS 声明式思维：**
```typescript
@Component
struct ClickCounter {
  @State count: number = 0;

  build() {
    Column() {
      Text(`点击了 ${this.count} 次`)  // 状态变了，UI 自动刷新
      Button("点击")
        .onClick(() => { this.count++; })
    }
  }
}
```

**思维转变核心：** 不要想着"如何更新 UI"，而是声明"UI 长什么样"。
你只需要修改 `@State` 数据，框架自动帮你刷新对应的 UI 部分。

### 案例 2：从 React Hooks 到 ArkTS 装饰器

**React 思维：**
```tsx
function Counter() {
  const [count, setCount] = useState(0);
  const [name, setName] = useState("");

  // useEffect 处理副作用
  useEffect(() => {
    document.title = `点击了 ${count} 次`;
  }, [count]);

  return (
    <div>
      <p>{count}</p>
      <button onClick={() => setCount(count + 1)}>+1</button>
      <input value={name} onChange={e => setName(e.target.value)} />
    </div>
  );
}
```

**ArkTS 思维：**
```typescript
@Component
struct Counter {
  @State count: number = 0;
  @State name: string = "";

  // @Watch 处理副作用，类似 useEffect
  @Watch('onCountChange')
  @State countForWatch: number = 0;

  onCountChange() {
    // 副作用处理
    console.info(`count changed to ${this.count}`);
  }

  build() {
    Column() {
      Text(`${this.count}`)
      Button("+1").onClick(() => { this.count++; })
      TextInput({ text: this.name })
        .onChange((value: string) => { this.name = value; })
    }
  }
}
```

**区别：**
- React 用 `useState` 返回 setter 函数，ArkTS 直接修改 `@State` 属性
- React 用 `useEffect` 监听依赖变化，ArkTS 用 `@Watch` 装饰器
- React 返回 JSX，ArkTS 在 `build()` 中用声明式 API

### 案例 3：从"手动状态管理"到"数据驱动 UI"

**旧思维：手动同步多处 UI**
```javascript
// 购物车：改了数据后要手动更新多处 UI
function updateCart(item) {
  cartItems.push(item);
  updateCartList();     // 更新列表 DOM
  updateCartCount();    // 更新角标数字
  updateTotalPrice();   // 更新总价
  updateCheckoutBtn();  // 更新结算按钮状态
}
```

**ArkTS 思维：只改数据，UI 自动同步**
```typescript
@Component
struct ShoppingCart {
  @State items: CartItem[] = [];
  @State totalPrice: number = 0;

  get itemCount(): number { return this.items.length; }  // 计算属性

  addItem(item: CartItem) {
    // 只需要操作数据
    this.items.push(item);
    this.totalPrice += item.price;
    // UI 自动更新！列表、角标、总价、按钮状态全部自动刷新
  }

  build() {
    Column() {
      // 列表自动响应 items 变化
      List() {
        ForEach(this.items, (item: CartItem) => {
          ListItem() { Text(item.name) }
        })
      }
      Text(`共 ${this.items.length} 件，合计 ${this.totalPrice} 元`)
      Button(this.items.length > 0 ? "去结算" : "购物车为空")
        .enabled(this.items.length > 0)
    }
  }
}
```

### 案例 4：从"面向对象继承"到"组合 + 装饰器"

**旧思维：类继承**
```typescript
// TS 中习惯用继承复用逻辑
abstract class BaseComponent {
  protected loading: boolean = false;
  protected error: string = "";

  protected loadData() {
    this.loading = true;
    // ...
  }
}

class UserList extends BaseComponent {
  users: User[] = [];
  refresh() {
    this.loadData();
    // ...
  }
}
```

**ArkTS 思维：组合 + @Observed**
```typescript
// 用 @Observed 类封装可复用状态逻辑
@Observed
class LoadState {
  loading: boolean = false;
  error: string = "";
}

// 多个组件共享同一个状态对象
@Component
struct UserList {
  @State loadState: LoadState = new LoadState();
  @State users: User[] = [];

  build() {
    if (this.loadState.loading) {
      LoadingProgress()
    } else {
      List() {
        ForEach(this.users, (user: User) => {
          ListItem() { Text(user.name) }
        })
      }
    }
  }
}

@Component
struct OrderList {
  @State loadState: LoadState = new LoadState();  // 复用同样的状态模型
  // ...
}
```

### 案例 5：从"DOM 事件监听"到"声明式事件绑定"

**旧思维：手动绑定/解绑事件**
```javascript
// Web 开发中需要手动管理事件生命周期
element.addEventListener('click', handleClick);
element.addEventListener('touchstart', handleTouch);
// 还要记得在组件销毁时解绑
element.removeEventListener('click', handleClick);
```

**ArkTS 思维：事件随组件生命周期自动管理**
```typescript
@Component
struct GestureCard {
  @State scale: number = 1;

  build() {
    Card() {
      Text("可缩放的卡片")
    }
    .scale({ x: this.scale, y: this.scale })
    .onClick(() => { /* 点击 */ })
    .gesture(
      PinchGesture()
        .onActionUpdate((event: GestureEvent) => {
          this.scale = event.scale;
        })
    )
    // 组件销毁时事件自动解绑，无需手动管理
  }
}
```

### 案例 6：条件渲染的思维转变

**旧思维：if-else 控制 DOM 增删**
```javascript
if (isLoggedIn) {
  showDashboard();
  hideLoginForm();
} else {
  hideDashboard();
  showLoginForm();
}
```

**ArkTS 思维：在 build() 中声明条件分支**
```typescript
@Component
struct AuthPage {
  @State isLoggedIn: boolean = false;

  build() {
    Column() {
      if (this.isLoggedIn) {
        DashboardView()     // 登录后显示
      } else {
        LoginForm()         // 未登录显示
      }
    }
  }
}
```

框架会自动根据 `isLoggedIn` 的变化切换显示内容，你不需要手动隐藏/显示。

### 案例 7：列表渲染的思维转变

**旧思维：手动创建/销毁列表项**
```javascript
function renderList(items) {
  const ul = document.getElementById("list");
  ul.innerHTML = "";  // 清空
  items.forEach(item => {
    const li = document.createElement("li");
    li.textContent = item.name;
    ul.appendChild(li);
  });
}
```

**ArkTS 思维：ForEach 声明式列表**
```typescript
@Component
struct ItemList {
  @State items: Item[] = [];

  build() {
    List() {
      ForEach(this.items, (item: Item) => {
        ListItem() {
          Row() {
            Text(item.name).fontSize(16)
            Text(item.price + " 元").fontColor('#999')
          }
        }
      }, (item: Item) => item.id)  // 第二参数是 keyGenerator，用于复用优化
    }
  }
}
// 当 items 数组变化时（增删改），列表自动差量更新
```

### 案例 8：生命周期的思维转变

**旧思维（Android/iOS）：在特定回调中做事**
```java
// Android
@Override
protected void onCreate(Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    setContentView(R.layout.activity_main);
    initData();         // 初始化数据
    startLocation();    // 开始定位
}
@Override
protected void onDestroy() {
    stopLocation();     // 停止定位
    unregisterReceiver();
    super.onDestroy();
}
```

**ArkTS 思维：组件生命周期回调**
```typescript
@Entry
@Component
struct MyPage {
  @State data: Item[] = [];
  private timerId: number = -1;

  // ---- 组件生命周期 ----
  aboutToAppear() {
    // build() 之前调用，适合初始化数据、发起网络请求
    this.loadData();
  }

  aboutToDisappear() {
    // 组件即将销毁，清理资源（定时器、监听器、网络请求）
    if (this.timerId !== -1) {
      clearInterval(this.timerId);
    }
  }

  onDidBuild() {
    // build() 完成后调用，适合需要 DOM 已就绪的操作
  }

  // ---- 页面级生命周期（仅 @Entry 页面可用） ----
  onPageShow() {
    // 页面每次可见时（从后台切回、路由返回）
  }

  onPageHide() {
    // 页面不可见时（切后台、跳转其他页面）
  }

  onBackPress(): boolean | void {
    // 用户按返回键时，返回 true 拦截默认行为
    return false;
  }

  build() {
    Column() {
      ForEach(this.data, (item: Item) => {
        Text(item.name)
      })
    }
  }

  async loadData() {
    // 网络请求...
  }
}
```

**生命周期完整顺序：**
```
aboutToAppear → build → onDidBuild → onPageShow → (用户交互) → onPageHide → aboutToDisappear
```

### 案例 9：全局状态管理的思维转变

**旧思维（Web）：Redux / Vuex / Pinia 等第三方库**
```javascript
// Redux
const store = createStore(reducer);
store.dispatch({ type: 'SET_USER', payload: user });
// 组件中 connect 或 useSelector
```

**ArkTS 思维：内置 AppStorage + 装饰器**
```typescript
// 全局状态存储（应用级别，所有组件共享）
AppStorage.setOrCreate('username', '');
AppStorage.setOrCreate('theme', 'light');
AppStorage.setOrCreate('isLoggedIn', false);

// 组件中双向绑定
@Component
struct Header {
  @StorageLink('username') username: string = '';
  @StorageLink('isLoggedIn') isLoggedIn: boolean = false;

  build() {
    Row() {
      if (this.isLoggedIn) {
        Text(`欢迎, ${this.username}`)
      } else {
        Button("登录")
      }
    }
  }
}

// 单向读取（修改不影响全局）
@Component
struct Footer {
  @StorageProp('theme') theme: string = 'light';

  build() {
    Text("底部信息")
      .fontColor(this.theme === 'dark' ? '#fff' : '#000')
  }
}

// 持久化到磁盘（App 重启后自动恢复）
PersistentStorage.persistProp('theme', 'light');
PersistentStorage.persistProp('username', '');

// 环境变量（系统级只读信息）
@Component
struct DeviceInfo {
  @StorageProp('theme') theme: string = 'light';

  build() {
    Text("当前主题: " + this.theme)
  }
}
```

**装饰器对比：**

| 装饰器 | 方向 | 数据源 | 用途 |
|--------|------|--------|------|
| `@StorageLink` | 双向 | AppStorage | 组件修改会同步到全局 |
| `@StorageProp` | 单向（只读） | AppStorage | 只读取，修改不影响全局 |
| `@LocalStorageLink` | 双向 | LocalStorage | 页面级别共享 |

### 案例 10：页面导航的思维转变

**旧思维：Router（类似 Web 的 history）**
```typescript
// ❌ Router 已被官方标记为"不推荐"
import { router } from '@kit.ArkUI';

// 跳转
router.pushUrl({ url: 'pages/Detail' });
// 传参
router.pushUrl({ url: 'pages/Detail', params: { id: 123 } });
// 返回
router.back();
```

**ArkTS 推荐思维：Navigation + NavPathStack**
```typescript
// 路由栈管理
@Entry
@Component
struct MainPage {
  @State navPathStack: NavPathStack = new NavPathStack();

  build() {
    Navigation(this.navPathStack) {
      // 首页内容
      HomePage()
    }
    .navDestination(this.Destinations)
  }

  @Builder
  Destinations(name: string, param: Object) {
    if (name === 'Detail') {
      DetailPage({ itemId: (param as Record<string, number>)['id'] })
    } else if (name === 'Settings') {
      SettingsPage()
    }
  }

  // 跳转到详情页
  goDetail(id: number) {
    this.navPathStack.pushPath({ name: 'Detail', param: { id: id } });
  }

  // 返回
  goBack() {
    this.navPathStack.pop();
  }

  // 替换当前页
  replaceTo(name: string) {
    this.navPathStack.replacePath({ name: name });
  }

  // 清空栈并跳转
  resetTo(name: string) {
    this.navPathStack.clear();
    this.navPathStack.pushPath({ name: name });
  }
}
```

**Router vs Navigation 对比：**

| 特性 | Router（不推荐） | Navigation（推荐） |
|------|-----------------|-------------------|
| 路由方式 | URL 字符串 | NavPathStack 栈操作 |
| 参数传递 | params 对象 | param + Builder 分发 |
| 多端适配 | 仅手机 | 手机+平板+折叠屏 |
| 转场动画 | 有限 | 丰富、可自定义 |
| 栈操作 | 简单 | push/pop/replace/clear/moveToTop |

### 案例 11：动画的思维转变

**旧思维（Web CSS）：class 切换 + transition**
```css
.box { transition: all 0.3s ease; }
.box.active { transform: scale(1.2); opacity: 0.8; }
```
```javascript
element.classList.toggle('active');  // 手动触发
```

**ArkTS 思维一：隐式动画（属性动画）**
```typescript
@Component
struct AnimatedButton {
  @State scale: number = 1;
  @State opacity: number = 1;

  build() {
    Button("点我")
      .scale({ x: this.scale, y: this.scale })
      .opacity(this.opacity)
      // 隐式动画：属性值变化时自动产生动画效果
      .animation({
        duration: 300,
        curve: Curve.EaseInOut,
      })
      .onClick(() => {
        this.scale = this.scale === 1 ? 1.2 : 1;
        this.opacity = this.opacity === 1 ? 0.6 : 1;
      })
  }
}
```

**ArkTS 思维二：显式动画（animateTo）**
```typescript
@Component
struct SlideCard {
  @State offsetX: number = -300;

  build() {
    Card() {
      Text("侧滑卡片")
    }
    .offset({ x: this.offsetX })
    .onAppear(() => {
      // 显式动画：精确控制动画过程
      animateTo({
        duration: 500,
        curve: Curve.FastOutSlowIn,
      }, () => {
        this.offsetX = 0;  // 所有在闭包中修改的 @State 都会产生动画
      })
    })
  }
}
```

**ArkTS 思维三：转场动画（transition）**
```typescript
@Component
struct FadePanel {
  @State isVisible: boolean = false;

  build() {
    Column() {
      Button("切换").onClick(() => { this.isVisible = !this.isVisible; })

      if (this.isVisible) {
        Text("我出现了！")
          // 定义组件出现/消失时的动画
          .transition(
            TransitionEffect.opacity(0).scale(0.5)
              .combine(TransitionEffect.translate({ y: 50 }))
          )
          .animation({ duration: 300 })
      }
    }
  }
}
```

### 案例 12：性能优化的思维转变

**旧思维（Web）：虚拟 DOM diff + 手动优化**
```javascript
// React: useMemo, useCallback, React.memo
const MemoComponent = React.memo(({ data }) => {
  const computed = useMemo(() => expensiveCalc(data), [data]);
  return <div>{computed}</div>;
});
```

**ArkTS 思维：框架内置优化机制**

**优化 1：`if` vs `visibility`——创建销毁 vs 显示隐藏**
```typescript
// ❌ 频繁切换时用 if，每次都会创建/销毁组件，开销大
build() {
  Column() {
    if (this.isVisible) {
      HeavyComponent()  // 每次显示都重新创建
    }
  }
}

// ✅ 频繁切换用 visibility，组件只创建一次
build() {
  Column() {
    HeavyComponent()
      .visibility(this.isVisible ? Visibility.Visible : Visibility.None)
  }
}
// 注意：visibility(Visibility.None) 仍然占用布局空间外的内存，但不会重新创建
```

**优化 2：LazyForEach 大列表懒加载**
```typescript
// 实现 IDataSource 接口
class LazyDataSource implements IDataSource {
  private data: Item[] = [];

  constructor(data: Item[]) { this.data = data; }

  totalCount(): number { return this.data.length; }
  getData(index: number): Item { return this.data[index]; }
  getDataIndex(item: Item): number {
    return this.data.findIndex(i => i.id === item.id);
  }
  registerDataChangeListener(listener: DataChangeListener) { /* ... */ }
  unregisterDataChangeListener(listener: DataChangeListener) { /* ... */ }
}

@Component
struct BigList {
  @State dataSource: LazyDataSource = new LazyDataSource([]);

  build() {
    List() {
      // LazyForEach 只渲染可见区域的项，滑动时按需创建
      LazyForEach(this.dataSource, (item: Item) => {
        ListItem() {
          Text(item.name)
        }
      }, (item: Item) => item.id)  // key 生成器，必须有！
    }
  }
}

// 对比：ForEach 会一次性创建所有列表项（数据量大时卡顿）
//       LazyForEach 只创建可见区域 + 缓冲区，内存和性能都更优
```

**优化 3：@Reusable 组件复用**
```typescript
// 标记组件可复用，滑动列表时不会反复创建/销毁
@Reusable
@Component
struct ProductCard {
  @State product: Product = new Product();

  aboutToReuse(params: Record<string, Object>) {
    // 组件被复用时调用，更新数据
    this.product = params['product'] as Product;
  }

  build() {
    Card() {
      Image(this.product.imageUrl)
      Text(this.product.name)
      Text(`¥${this.product.price}`)
    }
  }
}

// 在列表中使用
List() {
  LazyForEach(this.dataSource, (item: Product) => {
    ListItem() {
      ProductCard({ product: item })  // 自动复用
    }
  })
}
```

**性能优化决策树：**
```
列表数据量 > 100 条？
  ├─ 是 → 用 LazyForEach + @Reusable
  └─ 否 → ForEach 即可

组件频繁显示/隐藏切换？
  ├─ 是 → 用 visibility() 控制
  └─ 否 → if/else 即可

组件 build() 中有复杂计算？
  └─ 把计算移到 aboutToAppear 或 @Watch 中预处理，build() 只放 UI 描述
```

### 案例 13：异步编程的思维转变

**旧思维（JS）：回调 / Promise / async-await**
```javascript
// JS 中直接在 UI 代码里写 async
async function handleClick() {
  const data = await fetch('/api/users');  // 直接在 UI 线程等待
  const json = await data.json();
  renderList(json);  // 手动更新 UI
}
```

**ArkTS 思维：async/await + @State 自动刷新**
```typescript
import { http } from '@kit.NetworkKit';

@Component
struct UserList {
  @State users: User[] = [];
  @State isLoading: boolean = false;
  @State errorMsg: string = '';

  aboutToAppear() {
    this.fetchUsers();
  }

  async fetchUsers() {
    this.isLoading = true;
    this.errorMsg = '';
    try {
      let httpRequest = http.createHttp();
      let response = await httpRequest.request('https://api.example.com/users');
      if (response.responseCode === 200) {
        this.users = JSON.parse(response.result as string) as User[];
        // this.users 变化后，UI 自动刷新，不需要手动 render
      }
    } catch (err) {
      this.errorMsg = '加载失败';
    } finally {
      this.isLoading = false;
      // isLoading 变化后，Loading 组件自动消失
    }
  }

  build() {
    Column() {
      if (this.isLoading) {
        LoadingProgress().width(50).height(50)
      } else if (this.errorMsg !== '') {
        Text(this.errorMsg)
        Button("重试").onClick(() => { this.fetchUsers(); })
      } else {
        List() {
          ForEach(this.users, (user: User) => {
            ListItem() { Text(user.name) }
          })
        }
      }
    }
  }
}
```

**关键区别：**
- ArkTS 中 `async/await` 用法和 JS 基本一致
- 但 UI 更新不需要手动操作——修改 `@State` 属性后框架自动刷新
- 注意在 `aboutToDisappear` 中取消未完成的请求，避免内存泄漏

### 案例 14：对象操作的思维转变

这是从 TS/JS 转 ArkTS 时**日常踩坑最多**的地方。JS 中对对象的各种"随手操作"在 ArkTS 中几乎全部受限。

**旧思维（JS/TS）：随手创建、合并、扩展对象**
```javascript
// JS 中很常见的写法
let user = { name: "Tom", age: 25 };           // 匿名对象字面量
user.city = "Beijing";                          // 动态加属性
let merged = Object.assign({}, user, extra);    // 合并对象
let copy = { ...user };                         // 展开拷贝
let keys = Object.keys(user);                   // 遍历属性
for (let key in user) { console.log(key); }     // for...in 遍历
```

**ArkTS 思维：一切对象操作都要"先定义、后使用"**

```typescript
// ===== 1. 创建对象：必须显式类型 =====

// ❌ JS 习惯
let user = { name: "Tom", age: 25 };

// ✅ ArkTS：先定义 interface/class
interface User { name: string; age: number }
let user: User = { name: "Tom", age: 25 };


// ===== 2. 扩展对象：不能动态加属性 =====

// ❌ JS 习惯
user.city = "Beijing";

// ✅ ArkTS：在定义时就要包含所有可能的字段
interface User {
  name: string;
  age: number;
  city?: string;  // 可选属性
}
let user: User = { name: "Tom", age: 25 };
user.city = "Beijing";  // ✅ 现在可以了


// ===== 3. 合并对象：不能用 Object.assign 和展开 =====

// ❌ JS 习惯
let merged = Object.assign({}, user, { city: "Beijing" });
let merged = { ...user, city: "Beijing" };

// ✅ ArkTS：手动逐属性
interface UserWithCity { name: string; age: number; city: string }
let merged: UserWithCity = {
  name: user.name,
  age: user.age,
  city: "Beijing"
};

// ✅ 或封装工厂方法
class UserWithCity {
  name: string;
  age: number;
  city: string;

  constructor(name: string, age: number, city: string) {
    this.name = name;
    this.age = age;
    this.city = city;
  }

  static fromUser(user: User, city: string): UserWithCity {
    return new UserWithCity(user.name, user.age, city);
  }
}
let merged = UserWithCity.fromUser(user, "Beijing");


// ===== 4. 遍历属性：用 Object.keys 代替 for...in =====

// ❌ JS 习惯
for (let key in user) { console.log(key, user[key]); }

// ✅ ArkTS
Object.keys(user).forEach((key: string) => {
  console.log(key);
});


// ===== 5. 函数参数和返回值：不能用内联类型 =====

// ❌ JS/TS 习惯
function findUser(id: number): { name: string, age: number } | null {
  return { name: "Tom", age: 25 };
}

// ✅ ArkTS：提取成 interface
interface User { name: string; age: number }
function findUser(id: number): User | null {
  let result: User = { name: "Tom", age: 25 };
  return result;
}


// ===== 6. 动态 key-value：用 Map 或 Record =====

// ❌ JS 习惯：用对象当字典
let dict = {};
dict["key1"] = "value1";
dict["key2"] = "value2";

// ✅ ArkTS 方案一：Record
let dict: Record<string, string> = {};
dict["key1"] = "value1";

// ✅ ArkTS 方案二：Map（推荐，语义更清晰）
let dict = new Map<string, string>();
dict.set("key1", "value1");
dict.set("key2", "value2");
let val = dict.get("key1");
dict.has("key1");       // 检查是否存在
dict.delete("key1");    // 删除条目
dict.forEach((value, key) => { /* 遍历 */ });
```

**核心原则：先定义结构，再操作数据**
```
JS 思维：   创建 → 随意扩展 → 随意合并 → 动态遍历
ArkTS 思维：定义 interface/class → 创建实例 → 按预定义结构访问
```

---

## 语法限制完整速查表

| 类别 | TS/JS 可用 | ArkTS 限制 |
|------|-----------|-----------|
| `any` 类型 | ✅ | ❌ 完全禁用 |
| `unknown` 类型 | ✅ | ❌ 完全禁用 |
| 内联匿名对象类型 `{ a: number }` | ✅ | ❌ 必须用 `interface` 或 `class` |
| `var` 声明 | ✅ | ❌ 只能用 `let`/`const` |
| `eval()` / `new Function()` | ✅ | ❌ 禁用 |
| `delete` 操作符 | ✅ | ❌ 不能删除对象属性 |
| `for...in` 循环 | ✅ | ❌ 禁用，用 `Object.keys().forEach()` |
| 一元 `+` 运算符 | ✅ | ❌ 禁用，用 `Number()` |
| 对象展开 `...obj` | ✅ | ❌ 仅数组和函数参数可展开 |
| 动态属性添加/删除 | ✅ | ❌ 对象布局运行时不可变 |
| `prototype` 修改 | ✅ | ❌ 禁用 |
| `#` 私有字段 | ✅ | ❌ 用 `private` 关键字 |
| 生成器函数 `function*` | ✅ | ❌ 不支持 |
| `arguments` 对象 | ✅ | ❌ 用 `...args` 剩余参数 |
| 匿名类 `new class {}` | ✅ | ❌ 必须命名类 |
| `as const` 断言 | ✅ | ❌ 不支持 |
| 向下类型断言 | ✅ | ❌ 只能向上转型 |
| 确定赋值断言 `!:` | ✅ | ❌ 必须赋初值 |
| `Proxy` | ✅ | ❌ 不支持 |
| `Object.assign()` | ✅ | ❌ 禁用，手动逐属性赋值 |
| `Object.defineProperty` | ✅ | ❌ 不支持 |
| `Object.seal()` / `setPrototypeOf()` | ✅ | ❌ 不支持 |
| Pick/Omit/ReturnType 等工具类型 | ✅ | ❌ 仅支持 Partial/Required/Readonly/Record |
| 独立/静态函数中的 `this` | ✅ | ❌ 只能在实例方法中使用 |
| `call`/`apply`/`bind` | ✅ | ❌ 不能动态改 this |
| UMD 模块 | ✅ | ❌ 仅 ESM |
| CommonJS `require` | ✅ | ❌ 仅 ESM `import` |

---

## 第三部分：当前项目如何调用 Native 库

### 架构总览

当前项目使用 **HarmonyOS NAPI (Node-API)** 实现 ArkTS 与 C++ 的通信。完整调用链路如下：

```
┌─────────────────────────────────────────────────────────┐
│  ArkTS 层                                                │
│  entry/src/main/ets/pages/Index.ets                     │
│  import testNapi from 'libentry.so'                     │
│  testNapi.add(2, 3)                                     │
├─────────────────────────────────────────────────────────┤
│  依赖解析层                                               │
│  entry/oh-package.json5                                 │
│  "libentry.so": "file:./src/main/cpp/types/libentry"    │
├─────────────────────────────────────────────────────────┤
│  类型声明层（桥接）                                        │
│  entry/src/main/cpp/types/libentry/Index.d.ts           │
│  export const add: (a: number, b: number) => number     │
├─────────────────────────────────────────────────────────┤
│  C++ 实现层                                               │
│  entry/src/main/cpp/napi_init.cpp                       │
│  napi_module_register → Init → Add                      │
├─────────────────────────────────────────────────────────┤
│  构建层                                                   │
│  entry/src/main/cpp/CMakeLists.txt                      │
│  add_library(entry SHARED napi_init.cpp)                │
│  target_link_libraries(entry PUBLIC libace_napi.z.so)   │
└─────────────────────────────────────────────────────────┘
```

### 1. C++ 层：Native 函数实现与模块注册

**文件：** `entry/src/main/cpp/napi_init.cpp`

```cpp
#include "napi/native_api.h"

// ① 实现 Native 函数
static napi_value Add(napi_env env, napi_callback_info info)
{
    size_t argc = 2;
    napi_value args[2] = {nullptr};
    napi_get_cb_info(env, info, &argc, args, nullptr, nullptr);

    double value0;
    napi_get_value_double(env, args[0], &value0);

    double value1;
    napi_get_value_double(env, args[1], &value1);

    napi_value sum;
    napi_create_double(env, value0 + value1, &sum);
    return sum;
}

// ② 模块初始化：注册导出函数
EXTERN_C_START
static napi_value Init(napi_env env, napi_value exports)
{
    napi_property_descriptor desc[] = {
        { "add", nullptr, Add, nullptr, nullptr, nullptr, napi_default, nullptr }
    };
    napi_define_properties(env, exports, sizeof(desc) / sizeof(desc[0]), desc);
    return exports;
}
EXTERN_C_END

// ③ 声明模块信息
static napi_module demoModule = {
    .nm_version = 1,
    .nm_flags = 0,
    .nm_filename = nullptr,
    .nm_register_func = Init,
    .nm_modname = "entry",        // 模块名，需与 .so 文件名对应
    .nm_priv = ((void*)0),
    .reserved = { 0 },
};

// ④ 在动态库加载时自动注册模块
extern "C" __attribute__((constructor)) void RegisterEntryModule(void)
{
    napi_module_register(&demoModule);
}
```

**关键概念解释：**

| 概念 | 说明 |
|------|------|
| `napi_env` | NAPI 环境句柄，所有 NAPI 调用都需要它 |
| `napi_value` | JS 值的句柄，代表 ArkTS 侧传入的参数或要返回的值 |
| `napi_callback_info` | 回调信息，包含参数列表、this 指针等 |
| `EXTERN_C_START/END` | 宏，确保 C++ 编译器生成 C 兼容的符号 |
| `nm_modname` | 模块名，必须与共享库名称匹配（`entry` → `libentry.so`） |
| `__attribute__((constructor))` | GCC/Clang 特性，库加载时自动执行注册函数 |

### 2. 构建层：CMakeLists.txt 配置

**文件：** `entry/src/main/cpp/CMakeLists.txt`

```cmake
cmake_minimum_required(VERSION 3.5.0)
project(saytotype)

set(NATIVERENDER_ROOT_PATH ${CMAKE_CURRENT_SOURCE_DIR})

# Hvigor 构建系统注入的依赖查找文件
if(DEFINED PACKAGE_FIND_FILE)
    include(${PACKAGE_FIND_FILE})
endif()

# 头文件搜索路径
include_directories(${NATIVERENDER_ROOT_PATH}
                    ${NATIVERENDER_ROOT_PATH}/include)

# 编译为共享库 libentry.so
add_library(entry SHARED napi_init.cpp)

# 链接 HarmonyOS NAPI 运行时库
target_link_libraries(entry PUBLIC libace_napi.z.so)
```

**说明：**
- `add_library(entry SHARED ...)` 生成 `libentry.so`
- `libace_napi.z.so` 是 HarmonyOS 系统提供的 NAPI 运行时库
- `include/` 目录可用于放置自定义头文件（当前尚未创建）
- `PACKAGE_FIND_FILE` 由 Hvigor 构建系统注入，用于解析 ohpm 依赖中的 native 包

**构建配置（`entry/build-profile.json5`）：**

```json5
{
  "externalNativeOptions": {
    "path": "./src/main/cpp/CMakeLists.txt",
    "abiFilters": ["arm64-v8a", "x86_64"]  // 目标架构
  }
}
```

- **编译器：** BiSheng Clang 15.0.4（华为基于 LLVM 的工具链）
- **目标架构：** `arm64-v8a`（真机）和 `x86_64`（模拟器）

### 3. 桥接层：类型声明与包配置

**类型声明文件：** `entry/src/main/cpp/types/libentry/Index.d.ts`

```typescript
export const add: (a: number, b: number) => number;
```

这是 ArkTS 编译器能"看到"的接口定义。当你在 ArkTS 中 `import` 这个 `.so` 时，IDE 和编译器依赖此文件提供类型提示和类型检查。

**包配置文件：** `entry/src/main/cpp/types/libentry/oh-package.json5`

```json5
{
  "name": "libentry.so",
  "types": "./Index.d.ts",
  "version": "1.0.0",
  "description": "Please describe the basic information."
}
```

关键字段：
- `name`: 必须与 `.so` 文件名一致（`libentry.so`）
- `types`: 指向类型声明文件

### 4. ArkTS 层：调用 Native 函数

**文件：** `entry/src/main/ets/pages/Index.ets`

```typescript
import { hilog } from '@kit.PerformanceAnalysisKit';
import testNapi from 'libentry.so';  // 通过 oh-package.json5 的依赖映射解析

const DOMAIN = 0x0000;

@Entry
@Component
struct Index {
  @State message: string = 'Hello World';

  build() {
    Row() {
      Column() {
        Text(this.message)
          .fontSize($r('app.float.page_text_font_size'))
          .fontWeight(FontWeight.Bold)
          .onClick(() => {
            this.message = 'Welcome';
            // 调用 Native C++ 函数
            hilog.info(DOMAIN, 'testTag', 'Test NAPI 2 + 3 = %{public}d', testNapi.add(2, 3));
          })
      }
      .width('100%')
    }
    .height('100%')
  }
}
```

**依赖映射（`entry/oh-package.json5`）：**

```json5
{
  "dependencies": {
    "libentry.so": "file:./src/main/cpp/types/libentry"
  }
}
```

`import testNapi from 'libentry.so'` 的解析流程：
1. ArkTS 编译器在 `oh-package.json5` 中找到 `libentry.so` 的本地路径
2. 读取 `types/libentry/oh-package.json5` 中的 `types` 字段
3. 加载 `Index.d.ts` 获得类型信息
4. 运行时通过 NAPI 找到编译好的 `libentry.so` 动态库执行实际函数

### 5. Mock 层：测试环境支持

**Mock 配置：** `entry/src/mock/mock-config.json5`

```json5
{
  "libentry.so": {
    "source": "src/mock/Libentry.mock.ets"
  }
}
```

**Mock 实现：** `entry/src/mock/Libentry.mock.ets`

```typescript
const NativeMock: Record<string, Object> = {
  'add': (a: number, b: number) => {
    return a + b;
  },
};

export default NativeMock;
```

在 DevEco Studio 预览器或单元测试环境中，Native `.so` 无法直接运行。Mock 机制会自动用纯 ArkTS 实现替换 Native 调用。

### 6. 如何添加新的 Native 函数

以添加一个 `multiply(a, b)` 函数为例：

**Step 1 - C++ 实现（`napi_init.cpp`）：**

```cpp
// 添加新函数
static napi_value Multiply(napi_env env, napi_callback_info info)
{
    size_t argc = 2;
    napi_value args[2] = {nullptr};
    napi_get_cb_info(env, info, &argc, args, nullptr, nullptr);

    double value0, value1;
    napi_get_value_double(env, args[0], &value0);
    napi_get_value_double(env, args[1], &value1);

    napi_value result;
    napi_create_double(env, value0 * value1, &result);
    return result;
}

// 在 Init 函数中注册
static napi_value Init(napi_env env, napi_value exports)
{
    napi_property_descriptor desc[] = {
        { "add", nullptr, Add, nullptr, nullptr, nullptr, napi_default, nullptr },
        { "multiply", nullptr, Multiply, nullptr, nullptr, nullptr, napi_default, nullptr }
    };
    napi_define_properties(env, exports, sizeof(desc) / sizeof(desc[0]), desc);
    return exports;
}
```

**Step 2 - 类型声明（`Index.d.ts`）：**

```typescript
export const add: (a: number, b: number) => number;
export const multiply: (a: number, b: number) => number;
```

**Step 3 - ArkTS 调用：**

```typescript
import testNapi from 'libentry.so';
let result = testNapi.multiply(3, 4); // 12
```

**Step 4 - Mock 更新（`Libentry.mock.ets`）：**

```typescript
const NativeMock: Record<string, Object> = {
  'add': (a: number, b: number) => a + b,
  'multiply': (a: number, b: number) => a * b,
};
```

### 7. 如何集成预编译的第三方 .so 库

如果有一个已编译好的 `.so` 文件（如 `libthirdparty.so`），集成步骤如下：

**Step 1 - 放置 .so 文件：**

```
entry/libs/
├── arm64-v8a/
│   └── libthirdparty.so
└── x86_64/
    └── libthirdparty.so
```

**Step 2 - 创建类型声明目录：**

```
entry/src/main/cpp/types/libthirdparty/
├── oh-package.json5
└── Index.d.ts
```

`oh-package.json5`:
```json5
{
  "name": "libthirdparty.so",
  "types": "./Index.d.ts",
  "version": "1.0.0"
}
```

`Index.d.ts`:
```typescript
// 根据第三方库的实际 API 声明
export const someFunction: (input: string) => number;
```

**Step 3 - 添加依赖：**

`entry/oh-package.json5`:
```json5
{
  "dependencies": {
    "libentry.so": "file:./src/main/cpp/types/libentry",
    "libthirdparty.so": "file:./src/main/cpp/types/libthirdparty"
  }
}
```

**Step 4 - 如果需要通过自己的 NAPI 模块包装第三方库：**

在 `CMakeLists.txt` 中链接第三方库：
```cmake
add_library(entry SHARED napi_init.cpp)
target_link_libraries(entry PUBLIC
    libace_napi.z.so
    ${CMAKE_CURRENT_SOURCE_DIR}/../../libs/${OHOS_ARCH}/libthirdparty.so
)
```

然后在 C++ 代码中调用第三方库的函数，通过 NAPI 暴露给 ArkTS。

**Step 5 - 在 ArkTS 中调用：**

```typescript
import thirdParty from 'libthirdparty.so';
let result = thirdParty.someFunction("hello");
```

### 8. NAPI 常用数据类型转换速查表

| ArkTS 类型 | NAPI C 类型 | 转换函数 |
|-----------|-------------|---------|
| `number` | `double` | `napi_get_value_double` / `napi_create_double` |
| `number` (整数) | `int32_t` | `napi_get_value_int32` / `napi_create_int32` |
| `string` | `char[]` | `napi_get_value_string_utf8` / `napi_create_string_utf8` |
| `boolean` | `bool` | `napi_get_value_bool` / `napi_get_boolean` |
| `ArrayBuffer` | `void*` | `napi_get_arraybuffer_info` |
| `object` | `napi_value` | `napi_get_named_property` / `napi_set_named_property` |
| `Array` | `napi_value` | `napi_get_element` / `napi_set_element` |
| `null` | - | `napi_get_null` |
| `undefined` | - | `napi_get_undefined` |
| `Function` | `napi_value` | `napi_call_function` |
| `Promise` | `napi_deferred` | `napi_create_promise` / `napi_resolve_deferred` |

### 9. 异步操作模式

如果 Native 函数需要执行耗时操作（如文件 I/O、网络请求），不能阻塞 UI 线程。需要使用异步模式：

```cpp
// 使用 napi_threadsafe_function 从工作线程回调 ArkTS
static napi_value AsyncWork(napi_env env, napi_callback_info info) {
    // 1. 获取 ArkTS 传入的回调函数
    napi_value callback;
    size_t argc = 1;
    napi_get_cb_info(env, info, &argc, &callback, nullptr, nullptr);

    // 2. 创建线程安全函数
    napi_threadsafe_function tsfn;
    napi_create_threadsafe_function(env, callback, nullptr, nullptr,
        0, 1, nullptr, nullptr, nullptr, nullptr, &tsfn);

    // 3. 在工作线程中调用
    // std::thread([tsfn]() {
    //     napi_call_threadsafe_function(tsfn, result, napi_tsfn_blocking);
    //     napi_release_threadsafe_function(tsfn, napi_tsfn_release);
    // }).detach();

    return nullptr;
}
```

---

## 项目文件索引

| 文件 | 路径 | 作用 |
|------|------|------|
| NAPI C++ 源码 | `entry/src/main/cpp/napi_init.cpp` | Native 函数实现与模块注册 |
| CMake 配置 | `entry/src/main/cpp/CMakeLists.txt` | 编译配置，链接 NAPI 库 |
| 类型声明 | `entry/src/main/cpp/types/libentry/Index.d.ts` | NAPI 导出接口的 TS 声明 |
| 包配置 | `entry/src/main/cpp/types/libentry/oh-package.json5` | Native 模块包描述 |
| ArkTS 页面 | `entry/src/main/ets/pages/Index.ets` | ArkTS 调用 native 的入口 |
| 模块依赖 | `entry/oh-package.json5` | libentry.so 依赖映射 |
| Mock 实现 | `entry/src/mock/Libentry.mock.ets` | 预览/测试用的 mock |
| Mock 配置 | `entry/src/mock/mock-config.json5` | Mock 映射配置 |
| 模块构建配置 | `entry/build-profile.json5` | ABI 过滤和 CMake 路径 |
| 根构建配置 | `build-profile.json5` | BiSheng 编译器、SDK 版本 |
| 模块清单 | `entry/src/main/module.json5` | Ability 和页面路由配置 |

---

## 参考资源

- [华为官方 ArkTS 文档](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/arkts-overview)
- [TypeScript 到 ArkTS 迁移指南](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/typescript-to-arkts-migration-guide)
- [HarmonyOS NAPI 开发指南](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/napi-faq-about-common-basic)
- [三方动态链接库集成实践](https://developer.huawei.com/consumer/cn/doc/best-practices-V5/bpta-dynamic-link-library-V5)
