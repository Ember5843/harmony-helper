# ArkTS Syntax Constraints

Use this reference when editing `.ets` files or converting TypeScript/JavaScript to ArkTS.

## Type Discipline

- Do not use `any` or `unknown`.
- Do not rely on implicit `any`.
- Prefer explicit `interface` or `class` declarations for object shapes.
- Use unions and generics for variability:

```ts
interface UserInfo {
  name: string;
  age: number;
}

function identity<T>(value: T): T {
  return value;
}

let value: string | number = 'ready';
```

## Object Literals

ArkTS rejects anonymous inline object types in many positions. Define a named type first.

```ts
interface ListItem {
  id: number;
  label: string;
}

let items: ListItem[] = [];

function createItem(id: number, label: string): ListItem {
  return { id, label };
}
```

Avoid:

```ts
function createItem(): { id: number; label: string } {
  return { id: 1, label: 'A' };
}
```

## Utility Types

Allowed common utility types:

- `Partial<T>`
- `Required<T>`
- `Readonly<T>`
- `Record<K, V>`

Avoid TS-only utility-heavy designs such as `Pick`, `Omit`, `Exclude`, `Extract`, `ReturnType`, `Parameters`, and `Awaited`. Define a small explicit interface instead.

## Dynamic JavaScript Features

Avoid:

- `eval`
- `with`
- dynamic prototype changes
- anonymous classes
- deleting object properties as a data model
- monkey-patching objects or globals
- `Object.assign`, `Object.defineProperty`, `Object.setPrototypeOf`, and descriptor APIs

Prefer explicit assignment:

```ts
interface MergedInfo {
  name: string;
  age: number;
  city: string;
}

let merged: MergedInfo = {
  name: base.name,
  age: base.age,
  city: 'Beijing'
};
```

## Operators And Variables

- Use `let` and `const`; do not use `var`.
- Avoid unsupported destructuring patterns. Prefer direct property reads when unsure.
- Avoid unsafe downcasts. Prefer modeling the value with a correct union or base type.
- Do not depend on loose JavaScript coercion.

## ArkUI Components

- UI components are usually `struct` with decorators such as `@Entry`, `@Component`, and state decorators.
- Use declarative conditional/list rendering instead of DOM mutation.
- Keep event handlers typed and close to the component state they update.

```ts
@Component
struct CounterView {
  @State count: number = 0;

  build() {
    Column() {
      Text(`${this.count}`)
      Button('Add')
        .onClick(() => {
          this.count += 1;
        })
    }
  }
}
```
