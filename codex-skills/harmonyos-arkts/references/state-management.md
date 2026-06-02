# State Management

Use this reference when changing ArkUI state, parent-child data flow, or lifecycle-driven updates.

## Decorator Roles

- `@State`: private mutable state owned by the component.
- `@Prop`: parent-provided input. Treat as data from outside the component.
- `@Link`: two-way binding to parent state when the child must update the value.
- `@Provide` / `@Consume`: shared state across deeper component trees when local props become noisy.
- `@StorageProp` / `@StorageLink`: app storage-backed values when the existing project already uses storage.

Verify exact API availability with official docs when targeting a specific SDK.

## State Shape

- Define interfaces/classes for state objects and arrays.
- Prefer replacing state values over mutating untracked nested fields when UI refresh behavior is uncertain.
- Keep asynchronous loading states explicit.

```ts
interface LoadState {
  loading: boolean;
  message: string;
}

@State state: LoadState = { loading: false, message: '' };
```

## Parent-Child Flow

- Pass simple values down with `@Prop`.
- Use typed callback functions for child events.
- Use `@Link` only when the child semantically edits parent-owned state.

## Lifecycle

- Use lifecycle hooks such as `aboutToAppear` for page setup when the local project already follows that pattern.
- Cancel timers, subscriptions, or long-running work in the matching teardown hook when applicable.
- Do not map React `useEffect` mechanically; express the intended lifecycle in ArkUI terms.
