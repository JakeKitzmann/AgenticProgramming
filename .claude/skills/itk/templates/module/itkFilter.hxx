#ifndef itk@FILTER@_hxx
#define itk@FILTER@_hxx

namespace itk
{

template <typename TInputImage, typename TOutputImage>
@FILTER@<TInputImage, TOutputImage>::@FILTER@()
{
  // Create the internal filters once and connect them (guide §8.6).
  // m_AFilter = AFilterType::New();
  // m_BFilter = BFilterType::New();
  // m_BFilter->SetInput(m_AFilter->GetOutput());
}

template <typename TInputImage, typename TOutputImage>
void
@FILTER@<TInputImage, TOutputImage>::GenerateData()
{
  // 1. Feed this filter's input into the first internal filter.
  // m_AFilter->SetInput(this->GetInput());
  // 2. Forward exposed parameters, and set every fixed internal parameter explicitly,
  //    even when it equals the ITK default. Each line cites its register ID.
  // m_AFilter->SetSigma(m_Sigma);            // P2
  // m_BFilter->SetFullyConnected(true);      // P1  (D2)
  // 3. Graft this filter's output onto the last internal filter, run it, graft back.
  // m_BFilter->GraftOutput(this->GetOutput());
  // m_BFilter->Update();
  // this->GraftOutput(m_BFilter->GetOutput());
}

template <typename TInputImage, typename TOutputImage>
void
@FILTER@<TInputImage, TOutputImage>::PrintSelf(std::ostream & os, Indent indent) const
{
  Superclass::PrintSelf(os, indent);
  // os << indent << "Sigma: " << m_Sigma << std::endl;
}

} // namespace itk

#endif // itk@FILTER@_hxx
