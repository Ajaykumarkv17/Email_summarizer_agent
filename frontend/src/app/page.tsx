export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="text-center">
        <h1 className="text-4xl font-bold text-primary-600 mb-4">
          Email Agent Assistant
        </h1>
        <p className="text-gray-600 mb-8">
          AI-powered email management and recommendations
        </p>
        <a
          href="/login"
          className="bg-primary-600 hover:bg-primary-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
        >
          Get Started
        </a>
      </div>
    </main>
  );
}
