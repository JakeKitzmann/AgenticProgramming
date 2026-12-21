# cmake -DSRC=<ITK-src> -DTAG=<tag> -DSHA=<sha> -P VerifyPin.cmake
# Fails unless HEAD is SHA and TAG resolves to the same commit.
find_package(Git REQUIRED)
execute_process(COMMAND ${GIT_EXECUTABLE} -C ${SRC} rev-parse HEAD
  OUTPUT_VARIABLE head OUTPUT_STRIP_TRAILING_WHITESPACE RESULT_VARIABLE rc1)
execute_process(COMMAND ${GIT_EXECUTABLE} -C ${SRC} rev-parse "${TAG}^{commit}"
  OUTPUT_VARIABLE tagsha OUTPUT_STRIP_TRAILING_WHITESPACE RESULT_VARIABLE rc2)
if(NOT rc1 EQUAL 0 OR NOT head STREQUAL SHA)
  message(FATAL_ERROR "ITK checkout is at '${head}', expected ${SHA}.")
endif()
if(NOT rc2 EQUAL 0 OR NOT tagsha STREQUAL SHA)
  message(FATAL_ERROR "Tag ${TAG} resolves to '${tagsha}', but the pin is ${SHA}. Update ITK_GIT_TAG/ITK_GIT_SHA together in pixi.toml.")
endif()
message(STATUS "ITK pin OK: ${TAG} = ${SHA}")
