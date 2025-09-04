import { EnvelopeIcon, PhoneIcon, MapPinIcon, HeartIcon } from '@heroicons/react/24/outline'

const Footer = () => {
  return (
    <footer className="mt-16 border-t bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 grid grid-cols-1 md:grid-cols-3 gap-8">
        <div>
          <div className="flex items-center">
            <div className="h-8 w-8 bg-primary-600 rounded-lg flex items-center justify-center">
                <HeartIcon className="h-5 w-5 text-white" />
            </div>
            <span className="text-xl font-bold text-gray-900 pl-2">MedBot</span>
          </div>
          <p className="mt-3 text-sm text-gray-600">
            Your AI-powered companion for general health information and mood tracking.
          </p>
        </div>
        <div>
          <h4 className="text-sm font-semibold text-gray-900">Contact</h4>
          <ul className="mt-3 space-y-2 text-sm text-gray-600">
            <li className="flex items-center"><EnvelopeIcon className="h-4 w-4 mr-2" /> support@medbot.app</li>
            <li className="flex items-center"><PhoneIcon className="h-4 w-4 mr-2" /> +1 (555) 012-3456</li>
            <li className="flex items-center"><MapPinIcon className="h-4 w-4 mr-2" /> Remote • Worldwide</li>
          </ul>
        </div>
        <div>
          <h4 className="text-sm font-semibold text-gray-900">Legal</h4>
          <p className="mt-3 text-sm text-gray-600">
            MedBot provides general information only and is not a substitute for professional medical advice.
          </p>
        </div>
      </div>
      <div className="border-t py-4 text-center text-xs text-gray-500">© {new Date().getFullYear()} MedBot. All rights reserved.</div>
    </footer>
  )
}

export default Footer


