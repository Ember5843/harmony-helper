# ArkTS Syntax Constraints

Use this reference when editing `.ets` files, fixing ArkTS lint errors, or converting TypeScript/JavaScript to ArkTS. For exact official details, query:

```bash
harmonyos-docs outline typescript-to-arkts-migration-guide --json
harmonyos-docs assets arkts-more-cases --json
```

## Mental Model

ArkTS keeps TypeScript-style syntax but restricts dynamic features that hurt static checking, object layout stability, and runtime optimization. Prefer named types, explicit initialization, direct calls, and stable object shapes.

## High-Value Checks

- Use `let`/`const`; never use `var`.
- Do not use `any` or `unknown`; choose a concrete type, union, generic, class, interface, or `Record<K, V>`.
- Do not rely on structural typing. Use declared classes/interfaces and explicit conversions.
- Do not add/delete properties after object creation.
- Do not use destructuring assignment, destructuring declarations, or destructured function parameters.
- Do not use `Function.apply`, `Function.call`, `Function.bind`, generator functions, function properties, or nested function declarations.
- Do not use index signatures except through supported replacements such as `Record<string, T>`.
- Do not use `in`, `delete`, `with`, `globalThis`, `new.target`, `Symbol()`, JSX, UMD, import assertions, or `export =`.
- Do not use conditional types, mapped types, indexed access types, `this` types, `as const`, or broad utility-type-heavy designs.

## Concrete Types

Avoid:

```ts
function printObj(obj: any): void {
  console.info(obj);
}
```

Prefer:

```ts
function printObj(value: string): void {
  console.info(value);
}
```

For parsed JSON or dynamic key bags, prefer a bounded `Record` plus casts at the boundary:

```ts
class UserData {
  public id: number = 0;
  public name: string = '';

  load(raw: string): void {
    let value: Record<string, Object> = JSON.parse(raw);
    this.id = value.id as number;
    this.name = value.name as string;
  }
}
```

Do not let `Record<string, Object>` spread through application logic. Decode once, then move into typed models.

## Object Literals

Object literal types must be explicit and property names should be legal identifiers.

Avoid:

```ts
function createItem(): { id: number; label: string } {
  return { id: 1, label: 'A' };
}
```

Prefer:

```ts
interface ListItem {
  id: number;
  label: string;
}

function createItem(): ListItem {
  return { id: 1, label: 'A' };
}
```

When passing object literals to SDK APIs, import or declare the SDK/interface type and annotate the value before passing it.

```ts
interface WantInfo {
  bundleName: string;
  action: string;
  entities: string[];
}

let wantInfo: WantInfo = {
  bundleName: 'com.huawei.hmos.browser',
  action: 'ohos.want.action.viewData',
  entities: ['entity.system.browsable']
};
```

## Arrays

Array literals must contain elements whose type can be inferred consistently.

```ts
interface OptionItem {
  id: string;
  label: string;
}

let options: OptionItem[] = [
  { id: 'all', label: 'All' },
  { id: 'open', label: 'Open' }
];
```

Avoid mixed untyped arrays or arrays of anonymous object shapes. Use `Array<T>` or `T[]` and a named item type.

## Records And Indexing

Avoid index signatures:

```ts
function setValues(data: { [key: string]: string }): void {
  data['a'] = 'a';
}
```

Prefer:

```ts
function setValues(data: Record<string, string>): void {
  data['a'] = 'a';
}
```

Do not access known fields by string index:

```ts
interface Profile {
  name: string;
}

let profile: Profile = { name: 'Ada' };
let name: string = profile.name;
```

## Destructuring

ArkTS does not support destructuring assignment, destructuring variable declarations, or destructured parameters. Use explicit reads.

Avoid:

```ts
let { id, title } = item;
function render({ title }: ListItem): string {
  return title;
}
```

Prefer:

```ts
let id: number = item.id;
let title: string = item.title;

function render(item: ListItem): string {
  return item.title;
}
```

## Functions

- Prefer function declarations or typed arrow functions.
- Use arrows instead of function expressions when assigning callbacks.
- Add return types when inference is unclear, exported, async, generic, or callback-facing.
- Do not declare functions inside functions; lift helpers to module scope or class methods.
- Do not attach properties to functions.

Use function type aliases for callbacks:

```ts
type StringHandler = (value: string) => void;

function consume(handler: StringHandler): void {
  handler('ready');
}
```

Avoid call-signature interfaces:

```ts
interface Handler {
  (value: string): void;
}
```

## Classes

- Declare fields in the class body, not through constructor parameter properties.
- Do not use class expressions.
- Do not use `#private` fields; use normal visibility modifiers supported by the project.
- Do not treat classes as runtime objects for arbitrary metadata.
- A class cannot `implements` an interface in the ArkTS migration-rule set; prefer inheritance or redesign around an abstract/base class when needed.

Avoid:

```ts
class Person {
  constructor(readonly name: string) {}
}
```

Prefer:

```ts
class Person {
  public name: string;

  constructor(name: string) {
    this.name = name;
  }
}
```

Use concrete return types instead of `this` types:

```ts
class Chain {
  getInstance(): Chain {
    return this;
  }
}
```

## Constructors And Factories

Avoid construct signatures in object types:

```ts
type ControllerConstructor = {
  new (value: string): Controller;
};
```

Prefer typed factory functions:

```ts
type ControllerFactory = () => Controller;

class Controller {
  public value: string = '';

  constructor(value: string) {
    this.value = value;
  }
}

let createController: ControllerFactory = () => new Controller('abc');
```

## Generics And Utility Types

Use generics when they preserve concrete types:

```ts
function identity<T>(value: T): T {
  return value;
}
```

When inference fails or the official rule requires it, pass generic type arguments explicitly.

Common safe utility types:

- `Partial<T>`
- `Required<T>`
- `Readonly<T>`
- `Record<K, V>`

Avoid conditional types, mapped types, indexed access types, `Pick`, `Omit`, `Exclude`, `Extract`, `ReturnType`, `Parameters`, `Awaited`, and utility-heavy designs. Write a small named interface instead.

## Null Safety

Model optionality explicitly:

```ts
interface UserProfile {
  name: string;
  avatarUrl?: string;
}

function avatarOrDefault(profile: UserProfile): string {
  return profile.avatarUrl ?? 'default.png';
}
```

Use optional chaining and nullish coalescing for simple reads. Avoid non-null assertions unless the surrounding code has already proved the value is present.

## Operators And Statements

- Use `as T` for casts; do not use angle-bracket casts.
- Use `instanceof` and explicit type guards for narrowing.
- Replace `for .. in` with `Object.keys`, `Object.entries`, or typed arrays plus `for .. of`.
- Do not use the `in` operator; use typed fields, `Object.keys`, or map/record lookup patterns.
- Throw `Error` objects or supported concrete exception values, not arbitrary dynamic expressions.

## Modules

- Keep imports before other statements.
- `.ets` files may import `.ets`, `.ts`, or `.js` source; do not import `.ets` from `.ts` or `.js`.
- Avoid wildcard ambient module declarations, import assertions, UMD patterns, `require`, and `export =`.

## ArkUI Reminder

ArkUI components are usually `struct` with decorators such as `@Entry`, `@Component`, and state decorators. Keep UI declarative and state typed. For component and state details, use `arkui-components.md` and `state-management.md`.
