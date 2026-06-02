# Migration Patterns

Use this reference when converting JavaScript, TypeScript, React, or web UI patterns into ArkTS and ArkUI.

## Imperative UI To Declarative ArkUI

Do not translate DOM mutation directly. Move UI state into `@State`, `@Prop`, `@Link`, or local typed model objects, then render from state.

```ts
@Component
struct LoginStatus {
  @State isLoggedIn: boolean = false;

  build() {
    Column() {
      if (this.isLoggedIn) {
        Text('Logged in')
      } else {
        Text('Guest')
      }
    }
  }
}
```

## React Hooks To ArkTS State

- `useState` maps to component `@State`.
- Props map to `@Prop` or typed constructor/state wiring depending on the local pattern.
- Effects should be mapped to HarmonyOS lifecycle methods or explicit callbacks, not copied as generic reactive hooks.

## Lists

Use typed item models and ArkUI list builders. Avoid anonymous item object arrays.

```ts
interface TodoItem {
  id: number;
  title: string;
  done: boolean;
}

@Component
struct TodoList {
  @State items: TodoItem[] = [];

  build() {
    List() {
      ForEach(this.items, (item: TodoItem) => {
        ListItem() {
          Text(item.title)
        }
      }, (item: TodoItem) => item.id.toString())
    }
  }
}
```

## Events

Replace DOM event listeners with declarative component events such as `.onClick`, `.onChange`, `.onSubmit`, and typed callbacks.

## Navigation

Use HarmonyOS router/navigation APIs already present in the project. Keep route parameters typed and avoid ad hoc object maps.

## Async Work

Use `Promise<T>` with explicit return types. Avoid untyped JSON plumbing; decode into typed models before updating UI state.

```ts
interface ApiResult {
  title: string;
  count: number;
}

async function loadResult(): Promise<ApiResult> {
  // Fill from project-specific HTTP client.
  return { title: 'Ready', count: 1 };
}
```

## State Shape

Prefer small model interfaces and explicit state transitions over mutable bags:

- Good: `UserProfile`, `LoadingState`, `SearchResult`.
- Risky: `Record<string, Object>`, nested anonymous maps, or values typed as `Object`.
