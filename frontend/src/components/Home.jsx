import { Link } from 'react-router-dom'
import { ChatBubbleLeftRightIcon, HeartIcon, ChartBarIcon, ShieldCheckIcon, SparklesIcon } from '@heroicons/react/24/outline'

const Feature = ({ icon: Icon, title, desc }) => (
  <div className="p-6 rounded-xl bg-white/60 backdrop-blur border shadow-sm hover:shadow-md transition-shadow">
    <div className="h-10 w-10 rounded-lg bg-primary-100 text-primary-700 flex items-center justify-center mb-3">
      <Icon className="h-5 w-5" />
    </div>
    <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
    <p className="text-sm text-gray-600 mt-1">{desc}</p>
  </div>
)

const Home = () => {
  return (
    <div className="min-h-screen">
      {/* Hero with 3D card */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-primary-50 via-white to-secondary-50" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 md:py-24">
          <div className="grid md:grid-cols-2 gap-10 items-center">
            <div>
              <div className="inline-flex items-center px-3 py-1 rounded-full bg-primary-100 text-primary-700 text-xs font-medium mb-4">
                <SparklesIcon className="h-4 w-4 mr-1" /> New: Mood analytics with trends
              </div>
              <h1 className="text-4xl md:text-5xl font-extrabold text-gray-900 leading-tight">
                Your friendly medical assistant and mood companion
              </h1>
              <p className="mt-4 text-gray-600">
                Chat for general health guidance, track your mood daily, and visualize your well‑being over time.
              </p>
              <div className="mt-6 flex gap-3">
                <Link to="/register" className="btn-primary">Get Started</Link>
                <Link to="/chat" className="btn-secondary">Try the Chat</Link>
              </div>
            </div>
            <div className="flex justify-center">
              {/* 3D-ish card */}
              <div
                className="w-[320px] h-[420px] rounded-2xl bg-white shadow-2xl border relative"
                style={{
                  transform: 'perspective(1000px) rotateY(-8deg) rotateX(4deg)',
                  boxShadow: '0 30px 80px rgba(0,0,0,0.15)'
                }}
              >
                <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-primary-50/60 to-secondary-50/60" />
                <div className="relative p-6 h-full flex flex-col">
                  <div className="flex items-center gap-2">
                    <div className="h-8 w-8 bg-primary-600 rounded-lg" />
                    <span className="font-bold text-gray-900">MedBot</span>
                  </div>
                  <div className="mt-6 space-y-3 text-sm text-gray-700">
                    <div className="rounded-lg p-3 bg-gray-50">How can I improve my sleep?</div>
                    <div className="rounded-lg p-3 bg-primary-600 text-white self-end max-w-[75%]">
                      Try a consistent schedule, **wind down**, and limit screens before bed.
                    </div>
                    <div className="rounded-lg p-3 bg-gray-50 max-w-[85%]">
                      Don’t forget hydration and **daylight exposure** in the morning.
                    </div>
                  </div>
                  <div className="mt-auto pt-6 text-xs text-gray-500">
                    AI assistant preview
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <h2 className="text-2xl md:text-3xl font-bold text-gray-900 text-center">Why MedBot?</h2>
        <p className="text-center text-gray-600 mt-2 max-w-2xl mx-auto">Tools that help you make informed choices and understand your mood patterns.</p>
        <div className="mt-10 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <Feature icon={ChatBubbleLeftRightIcon} title="Smart Chat" desc="Get empathetic, general health info—fast." />
          <Feature icon={HeartIcon} title="Daily Mood" desc="Track how you feel with emoji and scale." />
          <Feature icon={ChartBarIcon} title="Trends & Insights" desc="Visualize progress with clear charts." />
          <Feature icon={ShieldCheckIcon} title="Privacy First" desc="Your data stays secure and private." />
        </div>
        <div className="text-center mt-10">
          <Link to="/register" className="btn-primary">Create your account</Link>
        </div>
      </section>
    </div>
  )
}

export default Home



