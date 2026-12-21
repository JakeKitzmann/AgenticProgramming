// C++ test for @FILTER@ (R3.4). Usage: itk@FILTER@Test <input> <output>
// The CTest entry compares <output> against test/Baseline/itk@FILTER@TestOutput.mha.
#include "itk@FILTER@.h"
#include "itkImageFileReader.h"
#include "itkImageFileWriter.h"
#include "itkTestingMacros.h"

int
itk@FILTER@Test(int argc, char * argv[])
{
  if (argc < 3)
  {
    std::cerr << "Usage: " << itkNameOfTestExecutableMacro(argv) << " <input> <output>" << std::endl;
    return EXIT_FAILURE;
  }

  constexpr unsigned int Dimension = 2;
  using PixelType = float;
  using ImageType = itk::Image<PixelType, Dimension>;
  using FilterType = itk::@FILTER@<ImageType>;

  auto filter = FilterType::New();
  ITK_EXERCISE_BASIC_OBJECT_METHODS(filter, @FILTER@, ImageToImageFilter);

  const auto input = itk::ReadImage<ImageType>(argv[1]);
  filter->SetInput(input);
  // filter->SetSigma(1.0);
  ITK_TRY_EXPECT_NO_EXCEPTION(filter->Update());
  ITK_TRY_EXPECT_NO_EXCEPTION(itk::WriteImage(filter->GetOutput(), argv[2]));

  std::cout << "Test finished." << std::endl;
  return EXIT_SUCCESS;
}
