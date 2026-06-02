# Native NAPI Bridge

Use this reference when adding or modifying C/C++ libraries called from ArkTS.

## Typical File Roles

- `entry/src/main/cpp/napi_init.cpp`: native functions and module registration.
- `entry/src/main/cpp/CMakeLists.txt`: native shared library build.
- `entry/src/main/cpp/types/libentry/Index.d.ts`: ArkTS type declarations for native exports.
- `entry/src/main/cpp/types/libentry/oh-package.json5`: native package metadata.
- `entry/src/mock/Libentry.mock.ets`: mock implementation for tests/preview when present.
- ArkTS pages import the native module, commonly as `import nativeModule from 'libentry.so';`.

## Add A Native Function

1. Implement a `napi_value` function in C++.
2. Validate argument count and types before reading values.
3. Add the function to the `napi_property_descriptor` array in module init.
4. Update the `.d.ts` declaration.
5. Update mock `.ets` behavior if tests or previews import the native module.
6. Rebuild with Hvigor/DevEco.

## Minimal C++ Pattern

```cpp
static napi_value Add(napi_env env, napi_callback_info info)
{
    size_t argc = 2;
    napi_value args[2] = {nullptr};
    napi_get_cb_info(env, info, &argc, args, nullptr, nullptr);

    double left = 0;
    double right = 0;
    napi_get_value_double(env, args[0], &left);
    napi_get_value_double(env, args[1], &right);

    napi_value result;
    napi_create_double(env, left + right, &result);
    return result;
}
```

## CMake Pattern

```cmake
add_library(entry SHARED napi_init.cpp)
target_link_libraries(entry PUBLIC libace_napi.z.so)
```

## ArkTS Declaration Pattern

```ts
export const add: (left: number, right: number) => number;
```

## ArkTS Usage Pattern

```ts
import testNapi from 'libentry.so';

let result: number = testNapi.add(2, 3);
```

## Safety Notes

- Do not assume arguments are present or correctly typed in native code.
- Convert NAPI values explicitly.
- Keep native module names aligned across `napi_module`, CMake target, type package, and ArkTS import path.
- If integrating third-party `.so` files, keep ABI directories and CMake/import metadata consistent with the project.
