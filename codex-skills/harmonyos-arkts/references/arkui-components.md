# ArkUI Components

Use this reference when creating or editing ArkUI screens, custom components, layouts, lists, dialogs, or navigation surfaces.

## Component Shape

- Prefer small `@Component struct` units with typed state and clear inputs.
- Keep `build()` declarative. Do not store component instances or mutate UI nodes manually.
- Put repeated UI into helper `@Builder` methods only when it reduces duplication.
- Keep event callbacks typed and update state through explicit assignments.

```ts
interface MenuItem {
  id: string;
  title: string;
}

@Component
struct MenuList {
  @State items: MenuItem[] = [];

  build() {
    List() {
      ForEach(this.items, (item: MenuItem) => {
        ListItem() {
          Text(item.title)
        }
      }, (item: MenuItem) => item.id)
    }
  }
}
```

## Layout

- Use `Column`, `Row`, `Stack`, `Flex`, `Grid`, `List`, and `Scroll` according to the existing page pattern.
- Keep dimensions stable for repeated controls and list rows to avoid layout jumps.
- Prefer resource colors/strings for app-level UI tokens.
- Avoid web CSS mental models such as DOM querying, class toggling, or manual reflow.

## Lists And Conditionals

- Use `ForEach` with a stable string key.
- Avoid anonymous object arrays; define item interfaces first.
- Use `if` branches in `build()` for state-based UI rather than hiding imperative views.

## Interaction

- Use ArkUI event modifiers such as `.onClick`, `.onChange`, `.onSubmit`, `.onAppear`, and `.onDisAppear`.
- Keep navigation and routing API usage aligned with nearby project code.
- For unknown component API details, query official docs with `harmonyos-docs search <component-name> --json`.
