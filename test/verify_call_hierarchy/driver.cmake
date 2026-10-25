# Load with CMAKE_PROJECT_goose_INCLUDE while configuring the repository root.
# At directory completion, replace only the compiler's entry translation unit.
function(goose_verify_call_hierarchy_driver)
    get_target_property(driver_sources goose SOURCES)
    list(REMOVE_ITEM driver_sources src/main.cpp)
    set_property(TARGET goose PROPERTY SOURCES ${driver_sources}
        "${CMAKE_CURRENT_FUNCTION_LIST_DIR}/driver.cpp")
endfunction()
cmake_language(DEFER CALL goose_verify_call_hierarchy_driver)
