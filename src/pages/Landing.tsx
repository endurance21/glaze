import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { cn } from '@/lib/utils';

const Landing = () => {
  const [animationComplete, setAnimationComplete] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    // Initialize theme from localStorage or system preference
    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const shouldBeDark = savedTheme === 'dark' || (!savedTheme && prefersDark);
    document.documentElement.classList.toggle('dark', shouldBeDark);

    // Mark animation as complete after all letters finish (last letter: 0.1 + 3*0.15 + 0.7 = 1.25s, add buffer)
    const timer = setTimeout(() => {
      setAnimationComplete(true);
    }, 1500);

    return () => clearTimeout(timer);
  }, []);

  const handleGetStarted = () => {
    navigate('/app');
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-center px-4">
        {/* Brand name with 3-second animation */}
        <div className="mb-8">
          <h1 className="text-8xl md:text-9xl font-bold tracking-tight">
            <span className="inline-block brand-container">
              {['g', 'l', 'a', 'z', 'e'].map((letter, index) => (
                <span
                  key={index}
                  className={cn(
                    "inline-block brand-letter",
                    animationComplete && "animation-complete"
                  )}
                  style={{
                    animationDelay: `${index * 0.15 + 0.1}s`,
                  }}
                >
                  {letter}
                </span>
              ))}
            </span>
          </h1>
        </div>

        {/* Tagline and Button - appear together with logo */}
        <div className="mt-8">
          <p className="text-xl md:text-2xl text-muted-foreground mb-12 font-light button-fade-in" style={{ animationDelay: '0.2s' }}>
            Securely chat with your personal Data
          </p>

          {/* CTA Button */}
          <button
            onClick={handleGetStarted}
            className="px-8 py-4 bg-primary text-primary-foreground rounded-lg font-semibold text-lg hover:bg-primary/90 transition-all duration-300 transform hover:scale-105 shadow-medium hover:shadow-large flex items-center gap-2 mx-auto button-fade-in group"
            style={{ animationDelay: '0.25s' }}
          >
            Dive in
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
        </div>
      </div>

      <style>{`
        .brand-container {
          display: inline-block;
        }

        .brand-letter {
          display: inline-block;
          color: hsl(var(--primary));
          opacity: 0;
          transform: translate3d(0, 50px, 0) scale(0.3);
          animation: brandReveal 0.7s cubic-bezier(0.16, 1, 0.3, 1) forwards;
          will-change: transform, opacity;
          backface-visibility: hidden;
          perspective: 1000px;
        }

        .brand-letter.animation-complete {
          opacity: 1 !important;
          transform: translate3d(0, 0, 0) scale(1) !important;
          will-change: auto;
        }

        @keyframes brandReveal {
          0% {
            opacity: 0;
            transform: translate3d(0, 50px, 0) scale(0.3);
          }
          60% {
            opacity: 0.95;
            transform: translate3d(0, -8px, 0) scale(1.08);
          }
          100% {
            opacity: 1;
            transform: translate3d(0, 0, 0) scale(1);
          }
        }


        .button-fade-in {
          opacity: 0;
          transform: translateY(20px);
          animation: buttonFadeIn 0.6s ease-out forwards;
        }

        @keyframes buttonFadeIn {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
      `}</style>
    </div>
  );
};

export default Landing;

